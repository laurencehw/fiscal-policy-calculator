# Changelog

Material changes to the Fiscal Policy Calculator. Trivial fixes are captured
in git history, not here.

## 2027-01-02: Search metadata, structured data, sitemap dates, and home share card

No score moves. Search and social metadata, structured data, sitemap timestamps, and the home share card now read live counts, figures, and export dates from `site_data/`.

- **Home metadata.** `/` and `/?vs=<id>` set their title and description from the exported proposal count and ten-year span while keeping `POSITIONING_ONE_SENTENCE` intact for README and other references.
- **Proposal titles and standalone share descriptions.** `/explore/[id]` titles now include the ten-year sign and figure (for example, `Keep No Tax on Tips After 2028: adds $42.2B over ten years`). Open Graph and Twitter descriptions use a standalone variant of `takeaway()` that says "the calculator's figure" instead of positional words like "below".
- **JSON-LD structured data.** Added a single `application/ld+json` block per page on `/` (`WebSite` and `Person`), `/explore/[id]` (`Dataset`), and `/data` (`Dataset` pointing to the frozen snapshots and JSON API). `SearchAction` is omitted until `/explore` supports `?q=` on `main`.
- **Sitemap dates.** Every entry in `web/app/sitemap.ts` now carries `lastModified` from `manifest.json`'s `scores_date`.
- **Home share card.** Replaced the decorative bars in `web/app/opengraph-image.tsx` with horizontal bars in the sign colors for three live proposals (overtime deduction, tariffs added since January 2025, and eliminating the Social Security cap), alongside the live proposal count and ten-year span.

## 2027-01-02: Home page lower sections

No score moves. The lower half of the home page (`web/components/HomeView.tsx`, `web/lib/home.ts`,
`web/app/globals.css`, `web/lib/home.test.ts`) now replaces "Or start from a question" with a three-tool
row driven by the static export, updates the audience doors, and adds an author and nightly-run line beside
the trust strip.

- **Three tools row.** Added link cards for Budget anatomy (FY2026 outlays read from `site_data/budget-anatomy.json`),
  Build (starting package count and names from `site_data/values.json`), and Social Security (depletion year and
  scheduled benefit cut from `site_data/social-security.json`).
- **Audience doors and removed question band.** Removed "Or start from a question", merged the Student and
  Instructor doors into Classroom (keeping `/classroom`, `/explore/top-rate-39-6#working` and `/tailor?classroom=1`),
  and added a General reader door linking to `/budget`, `/build` and `/explore?show=reduces&sort=size` so no link
  from the removed section is lost. Kept Journalist, Economist and "How to read a figure" as they were.
- **Author and nightly-run line.** Added a one-line byline below the trust strip linking Laurence Wilse-Samson to
  `AUTHOR_URL`, describing the site as a personal, non-commercial project (matching `/about`), and reading the last
  nightly run date from `site_data/manifest.json`.

## 2027-01-02: Home page first screen

No score moves. The opening screen of the home page (`web/components/HomeView.tsx`, `web/components/Compare.tsx`,
`web/lib/home.ts`, `web/lib/compare.ts`, `web/lib/compareData.ts`, `web/lib/site.ts`, `web/app/globals.css`) now
leads with plain copy, a search box and topic chips, and a tighter side-by-side comparison that fits above the fold
at 1280x800.

- **Hero, search and chips.** Updated the eyebrow, headline, lede and action buttons, added a plain GET search form
  to `/explore?q=...`, and added live topic chips for overtime, tips, tariffs, the Social Security cap, Social
  Security solvency (read from `site_data/social-security.json`) and Budget anatomy.
- **Default home pair.** Added `HOME_PAIR` (`overtime-deduction-permanent` and `ss-cap-eliminate`, keeping
  `DEFAULT_PAIR` unchanged for `/compare`), enforced its selection rule in `web/lib/home.test.ts`, and updated
  "Why these two?" to state that rule in plain words.
- **Compact home cards and phone layout.** Added a `home` variant on `Compare` with underlined proposal title links,
  single-line estimate badges, shorter charts, three-line like-for-like published comparisons linking to `#why-differ`,
  and footer links to full arithmetic, who pays and adding to a package. Placed the "Compare with" selector directly
  above the second card on phones and renamed the heading to "Compare two proposals."
- **Trust strip fixes.** `accuracySentence()` now omits the second clause when both rounded percentages match, and
  "Compare these, or add a third" sits inside the compare block above the trust strip.

## 2027-01-02 — Who claims tips and overtime, by pay

The pages on keeping the deductions for tips and overtime after 2028 gave every return in a class of income the same chance
of a claim, and every claim the same size. Both now go by each earner's pay. The plan is in
`planning/lanes/REVIEW_who_claims_tips_and_overtime.md`, written before the first score.

- **Overtime** (`overtime-deduction-permanent`) goes from $97.9B to **$125.0B** over fiscal 2026 to 2035, and from $121.3B to
  $154.9B with economic feedback. Overtime pay goes to people paid by the hour who work full weeks, and a dollar that they deduct
  saves more tax than on an average return.
- **Tips** (`tips-deduction-permanent`) go from $46.7B to **$42.2B**, and from $57.3B to $51.8B with economic feedback. People with tips
  have lower pay.
- **Beside CBO's estimates** the one for overtime is 23.8% under (40.4% before) and the one for tips 33.0% under (26.1% before). The
  average of the real-policy checks goes from 26.4% to 26.3%, over the same 79.
- **New inputs.** Two small tables in `data_files/deductions/`: the Treasury's shares of people with tips in 68 occupations, and tips and
  overtime in 20 groups of workers by pay, from eleven monthly files of the Census Bureau (`scripts/build_tips_overtime_by_pay.py`).
- **A check that sets nothing.** In the survey the extra half of overtime pay comes to $83.5B for 2025, where the Treasury's claims make
  $89.9B. Tips come to $52.5B on both sides.
- **Named on the page on tips.** Nearly half of the claims save nothing, because the return would owe no income tax anyway. If only people
  with taxable income had claimed, the cost would be about a quarter higher.

## 2027-01-02 — What companies paid of the minimum tax

Ending the 15% minimum tax on large companies carried one amount, set to what the Joint Committee on Taxation expected in
2022. The IRS has now counted the first year. The plan is in `planning/lanes/REVIEW_last_typed_amounts.md`.

- **The page** (`amt-repeal-corporate`) goes from $217.0B to **$66.3B** over fiscal 2026 to 2035, and from $284.7B to $86.9B
  with economic feedback. Companies reported $5.4B of this tax for 2023, where the Joint Committee had $34.7B for the first
  fiscal year. The tax stays at the same share of companies' profits, which CBO projects. That is an assumption, and the page says so.
- **The comparison is a test now** (`repeal_corporate_amt`). It was 2.0% over the Joint Committee because the amount had been set
  to come near it. It is 75.7% under, and it joins the real-policy checks. For that reason their average
  goes from 25.8% over 78 to 26.4% over 79. The tuned ones go from 9.9% over 9 to 10.9% over 8.
- **Left out, and named on the page.** The credit that a company gets in later years for what it pays, the July 2025 law, and the
  Treasury's notices of 2025 and 2026.
- **New inputs.** `data_files/corporate/minimum_tax_2023.csv`, read from two IRS documents, and companies' profits in the table of
  CBO's forecast. No page rests on a single typed-in yearly amount any more.

## 2027-01-02 — What the 2025 law does to tax rates on pay

No score moves. The methods page and `docs/VALIDATION.md` have one more check on the view with economic feedback.
The plan is in `planning/lanes/REVIEW_rates_under_the_2025_law.md`.

- **The check.** CBO prints what the 2025 law does to the income tax on one more dollar of pay in 2026 (2.7 points
  less) and to the tax over all income (2.0 points less). The calculator now works both out on the returns behind its
  scores, and finds 3.3 and 2.3 points less. With these, people would work 0.73% more hours on average from 2025 to
  2034, where CBO has 0.56%.
- **The gap lies in the law that would have come back after 2025.** For the laws of 2025 and 2026 the level of the
  rate agrees with CBO's yearly figures. The pages that count a change in work compare versions of today's law, so they stay.
- **A reason that can be shown in part.** State income tax on added pay can be deducted, and the calculation leaves that out.

## 2027-01-02 — What employer health coverage costs the income tax

The page on limiting the tax exclusion for employer health coverage started from an amount that is too small for a limit.
The plan is in `planning/lanes/REVIEW_employer_health_cost.md`.

- **The page** (`cap-employer-health-exclusion`) goes from $524.8B to **$604.3B** saved over fiscal 2026 to 2035, and from
  $632.8B to $728.5B with economic feedback. It took the Joint Committee on Taxation's cost of the whole exclusion, which
  counts that people without it could deduct their premiums as medical expenses. Under a limit most of the exclusion
  stays. The cost is now CBO's projection of the whole exclusion, and the Treasury's list of tax breaks says how much of it is income tax.
- **Beside CBO's estimate of the same limit** (`employer_health_limit_median`) it is 8.4% under, where it was 20.6%.
- **Two option checks run on the page's method**, each on what CBO projected at the time. They had a cost without a year and a
  response of 20% without a source. The option of December 2024 goes from 12.8% under CBO to 0.7% over. The one of
  December 2022 goes from 1.3% over to 14.6% under: two errors had offset each other there.
- **The page now shows a range.** Both options are scored the way the page is, so their class of option checks speaks for it.
- **A check on the curves of premiums.** CBO wrote in 2022 that 29% of premiums would be below its limits by 2032. The
  curves have 26%.
- **Retirement saving.** The assumed response of 30% is gone. No page and no comparison used it.

## 2027-01-02 — Two pages on the clean-energy credits that are left

The three pages on these credits answer for the law before July 2025. Two new ones rest on today's law and on the
Treasury's list of December 2026 of what each credit still costs. The plan is in
`planning/lanes/REVIEW_clean_energy_left.md`.

- **End the clean-energy credits that are left** (`clean-energy-credits-end`): from January 1, 2027 nobody earns one of the
  eight credits that the July 2025 law left open, plants that already run included. It saves $273.9B over fiscal 2026
  to 2035, and $379.7B with economic feedback. No published score of it was found.
- **Halve the clean-electricity credits, end two others** (`clean-energy-credits-halve`): the step in Tax Foundation's
  Option 75 of July 2026. It saves $119.4B, and $167.0B with economic feedback. This page is on Build, where it excludes
  the archived page on ending all of the credits.
- **A starting package on Build changed.** "Deficit hawk, protect the vulnerable" now takes the smaller step in place of ending
  the deduction for state and local taxes. Its list prices add up to $10,217.8B, and to $10,301.3B before. Build ranks the
  new option like a tax on companies, because nobody else claims these credits.
- **One more comparison** (`halve_clean_energy_credits`, a real-policy check): $124.4B beside Tax Foundation's $123.7B over
  the calendar years 2027 to 2036. The average of these checks falls because a row joined.
- **The first year of people who own a business.** They pay tax four times a year like companies, so the first fiscal year now
  has three quarters of their part as well. The archived page on ending all of the credits (`ira-clean-energy-repeal`) saves
  $1,128.4B by this, where it said $1,126.4B, and $1,520.8B with economic feedback ($1,517.5B before). Its comparison is 31.7%
  above Tax Foundation (31.4% before).
- **The Joint Committee on Taxation's own list** has other amounts for the same credits. The pages say by how much. It sets
  no score.
- **One more limit on four pages.** Credits that companies earned before the end and carry forward count as saved.
- **Build** calls the choice among these pages a "clean-energy credit option" (it was "IRA credit option").

## 2027-01-02 — The larger premium credits, on the amount published for each year

Bringing the larger premium tax credits back (`aca-ptc-extend-enhanced`) carried one amount typed for fiscal 2026 and set to come
close to a published total. The page now takes the amount that CBO and the Joint Committee on Taxation printed for each year
in September 2025 (publication 61734, Table 1, in `fiscal_model/data_files/ptc/cbo_larger_credits_extension.csv`). The plan is in
`planning/lanes/REVIEW_last_typed_amounts.md`.

- **The score** is +$349.8B over fiscal 2026 to 2035, where the page said +$365.7B, and +$467.4B with economic feedback ($493.3B
  before). The first year is $23.4B and was $30.5B.
- **The comparison** (`extend_enhanced_ptc`) repeats a published score and says so. It stays with the tuned rows, whose average
  is 9.9% over 9 (10.4% before) for that reason alone.
- **The page names one more limit.** CBO and the Joint Committee assumed that the larger credits would not lapse. They ended with
  2025, so a law passed now would cost nothing in fiscal 2026.
- **A helper in the code**, `estimate_ptc_cost`, adds up the years of a change that has an amount for each of them. It had raised
  the first one by 4% a year. No page uses it.

## 2027-01-02 — A second rehearsal of the move to CBO's next projection

No page, sentence or comparison changes today. CBO publishes its projections for 2027 to 2037 early this year, and
`scripts/rehearse_new_edition.py` was run again with the methods of the last two weeks in it. The plan and the outcome are in
`planning/lanes/REVIEW_rehearsal_january.md`.

- **Two pages would have begun again from the same amount.** Ending the minimum tax on large companies
  (`amt-repeal-corporate`) and bringing the larger premium credits back (`aca-ptc-extend-enhanced`) carry one amount typed for
  fiscal 2026. On ten years from 2027 both would have started with it a year later, and every year would have been about 4%
  too low. The amounts stay with their year now (`TYPED_AMOUNT_YEAR` in `amt.py` and `ptc.py`).
- **Build's overlaps** cover the ten years of the projection they are measured on.
- **Two sentences** on proposal pages work out their years instead of naming 2035.
- **Tests.** About thirty that hold a figure of February 2026 say so, and a new one finds every page with an amount of its
  own and scores it from two start years.
- **The steps for the day** (`docs/BASELINE_ROLLOVER.md`) have the new counts and four more inputs with a schedule of their
  own.

## 2027-01-02 — The clean-energy credits, on the Treasury's list of what each one costs

Three archived pages on the tax credits of the 2022 law had yearly amounts typed in, and none of them had a source. They
now rest on the Treasury's list of tax breaks of November 2024, the last one on the law before July 2025
(`fiscal_model/climate.py`, `scripts/build_clean_energy_credits.py`). The plan, the ranges written down before the lists were
opened and the outcome are in `planning/lanes/REVIEW_clean_energy_credits.md`. No amount was set to reach a published figure.

- **Ending all of the credits** (`ira-clean-energy-repeal`) saves $1,126.4B over fiscal 2026 to 2035, where the page said
  $783.0B, and $1,517.5B with economic feedback ($1,066.5B before).
- **Ending the credits for vehicles** (`ev-credit-repeal`) saves $166.3B ($228.4B before), and $248.7B with economic feedback
  ($311.1B). The page covers new, used and commercial vehicles now, because the Treasury has one line for all of them.
- **Keeping the credits after 2032** (`ira-clean-energy-extend`) costs $232.4B ($400.0B before), and $282.0B with economic
  feedback ($544.9B). All of it comes from fiscal 2033 on, where it was spread evenly over ten years.
- **Comparisons.** `repeal_ira_credits` was tuned to an older figure. Now it is a real-policy check, 31.4% above Tax
  Foundation's $851B, and the page says what the two count differently. `repeal_ev_credits` has the Joint Committee's three
  lines as its figure, $189.8B ($182.3B for two of them before), and comes out 4.1% below it (25.3% above before). So the
  real-policy checks average 26.3% over 77 (26.5% over 76 before), and the tuned ones 10.4% over 9 (10.1% over 10).
- **Today's law.** The archived page says what the same credits still cost: $364B over fiscal 2026 to 2035, on the Treasury's
  list of December 2026.
- **A figure corrected.** The Joint Committee's first score of the credits for vehicles is $12.5B over fiscal 2022 to 2031. The
  records had $14.2B, which counts charging stations too (JCX-18-22).
- **Python package.** `CLIMATE_BASELINE` and the helpers in `climate.py` for emissions, a clean electricity standard and the
  social cost of carbon are gone. No page used them, and their amounts had no source. A year before the Treasury's list
  begins gets a clear error, and ending a credit that has already run out saves nothing.

## 2027-01-01 — The 28% limit on gifts to charity, worked out on tax returns

The page `charitable-deduction-cap` added up $12.5 billion a year, typed in so that the score would land on $200 billion. No
document prints that figure for this policy. The score now works out on tax returns what the gifts of each year save under that
year's law, and takes what is above 28 cents on the dollar (`fiscal_model/charitable_gifts.py`). The plan, the ranges written
down before the first run and the outcome are in `planning/lanes/REVIEW_gift_limit.md`. No amount was set to reach a
published figure.

- **The page** raises $122.6B over fiscal 2026 to 2035, where it said $168.8B, and $158.3B with economic feedback ($220.2B
  before). Of the $122.6B, $20.1B is there because people would give less. In 2026, 2.3 million returns would pay more.
- **Who pays.** Of the tax of 2026, 88.0% falls on families with $1 million of income and more (91.2% before), 9.6% on those
  with $500,000 to $1 million (8.8%) and 2.5% on those with $200,000 to $500,000 (nothing before). The table comes from the
  household calculation. It used to take the tax rate at the bottom of each class of income.
- **Comparisons.** `cap_charitable` was tuned to $200B. Now it is a real-policy check, 38.7% below that figure. So the
  real-policy checks average 26.5% over 76 (26.3% over 75 before), and the tuned ones 10.1% over 10 (10.6% over 11).
- **A ceiling on gifts.** Nobody may deduct gifts of more than 60% of income, and some of the largest lists of deductions
  in the calculation had more. With the ceiling, two option checks on CBO's volume of December 2026 move. Ending all itemized
  deductions is 9.7% above CBO's figure (3.1% below before), and limiting what they save to 22% is 33.8% below (42.6%). The
  option checks average 8.7% over 54, as before. The pages on state and local taxes and on mortgage interest don't have the
  ceiling yet and did not move.
- **A ninth published table of who pays.** The deduction for gifts in the household file stands beside the Joint Committee's
  table for 2026 (JCX-56-26, p. 37). The average gap is 0.9 points, and the total is $77.0B in both.
- **Work and overlaps.** The view with economic feedback counts a change in work on this page too, so 38 of the 75 pages count
  none (39 before). Build's overlaps of this page with five others are worked out on the same rule. Beside a top rate of 39.6%
  the two raise more together, by 4.7% of the rate's score (4.1% before). Without the cap on state and local taxes the limit
  raises 11% less, because more of the people it reaches then pay the minimum tax. Build took 7% of it off before.
- **A second reader** listed ten faults. Eight are corrected, and two are described as simplifications. Gifts that save no tax no longer count in the response, which
  took $0.2B off the score. In the Python package, a limit written by hand got the response of another kind of limit, and an end to
  the deduction added up a typed $70B a year. Both are worked out on the returns now. The older app listed four pages on itemized
  deductions as scored by its second model, which then declined them.

## 2027-01-01 — A second reading of the whole site

The text of all 108 pages was read again for contradictions, outdated sentences and sums that don't add up, with a second
model as a reader. It listed 54 findings, and each was checked against the code or a source. No score, no table of who
pays and no total with economic feedback moved. The plan and its outcome are in
`planning/lanes/REVIEW_second_reading.md`, and three entries in the record of errors say what was wrong.

- **States page.** The ten states' rates, brackets, deductions and exemptions are those of tax year 2025, and so are the
  federal part and the median incomes. Six states had older ones. New York's tax falls by up to 2.3 points of income, at
  $1 million, and Georgia's by up to 2.5, at $10,000. Ohio's rises by up to 1.1. The share of returns that deduct state and
  local taxes and what they paid now come from the IRS file that also prices the cap by state, for 2022. In `states.json`
  they are `salt_deduction_share_2022` and `salt_paid_per_deduction_2022`. `effective_salt_rate`, `pct_itemizers`,
  `avg_salt_deduction_itemizers` and `effective_rate_change_ppts` are gone, because no source was on file for them.
- **Classroom.** Two exercises marked the result of their own formula as wrong, and the one on generations said that the
  net lifetime tax rate rises for younger cohorts, where its model has it fall. Its text, its checks and its questions now
  match the model, and a tax that begins in 2025 no longer reaches back to earlier pay.
- **Two published figures** are given as their tables print them: $222.2B for ending the company minimum tax ($220.0B
  before) and $1,349.9B for a 28% corporate rate ($1,347.0B). The tuned row is 2.0% off (3.0%) and the real-policy row
  29.2% (29.1%). The averages are 10.6% over the 11 tuned rows (10.7%) and 26.3% over the 75 real-policy checks (26.3%).
- **Today's deductions.** What the deduction for state and local taxes costs in the calculator over fiscal 2026 to 2030 is
  $227.6B ($223B before), now with the timing that the scores use.
- **Bill tracker.** Two laws signed on December 28 and 30, 2026, contain versions of five bills on the list, and the notes
  on those bills say so.
- **Smaller texts.** The largest credit in 2027 for a worker without children is $685, as the IRS has set it. The table of
  who pays under the Keep Your Pay Act says which part is worked out on families and which on tax returns. Pages that add
  up families one by one no longer show the same sum as a second estimate. Ask's notes on tariffs, multipliers, the 2017
  law and the clean-energy credits agree with the pages.

## 2027-01-01 — CBO's carbon taxes of 2018, 2020 and 2022, and when the money of a carbon tax arrives

CBO priced a tax on greenhouse gases in its volumes of December 2018, 2020 and 2022, as in the one of 2024. The
comparisons left those out, because the emissions and energy prices of their time were not on file.
`scripts/build_energy_inputs.py` now writes two more sets, from the outlooks that the Energy Information Administration
(EIA) published in February 2018 and March 2023. Each older set goes with CBO's inflation of its time and with the Joint
Committee on Taxation's percentages of its time for what other taxes lose. The new comparisons also led to a source for
an assumption on the two carbon tax pages. The plans, each with the ranges that were committed before the first score
and with the outcome, are `REVIEW_carbon_tax_older_volumes.md` and `REVIEW_carbon_tax_arrival.md` in `planning/lanes/`.

- **Four option checks join**, all for $25 a ton. The calculator is 6.7% below CBO for the option of 2018, 3.6% above for
  the one of 2020, and 13.2% and 12.9% above for two designs of 2022. A third design of 2022 leaves gasoline out, which
  the energy data here do not split from the rest of transportation, so it is not scored.
- **When the money arrives.** Both pages counted three quarters of a calendar year's tax in the same fiscal year, which
  was an assumption. CBO's carbon taxes bring in 64% to 67% of their second year in the first, and the calculator's more,
  so it looked too high. The Joint Committee twice scored a larger tax on coal that ran for exactly one calendar year,
  2020 and 2021. Of both together 78% arrives in the first of the two fiscal years, and the pages now use that share.
  The plan had expected less. CBO's low first years stay unexplained.
- **Scores.** Over ten years the $50 tax raises $1,689.5B ($1,684.1B before) and the one of $25 $904.5B ($901.6B). With
  economic feedback and interest they lower the deficit by $2,227.4B ($2,219.0B) and $1,190.9B ($1,186.4B). No other page
  and no package moved.
- **CBO's three designs of December 2024** take the Joint Committee's percentages of March 2024. They had today's, which
  count the law of July 2025. The calculator comes out 4.3% to 5.3% above CBO's figures (6.8% to 7.8% before).
- **Averages.** The 54 option checks are 8.7% off on average (8.8% over 50 before), their median is 5.5% (6.0%), and 49 of
  them are within 25% (45). The seven rows on carbon taxes are 7.2% off (7.2% over three). At least 48 option checks now
  have to be within 25% (44 before).
- **Two real-policy checks.** Tax Foundation's estimate of 2019 takes the Joint Committee's percentages of February 2020 as
  well, and the calculator comes out 6.1% below it (7.9% before). CBO's tax of December 2026 is missed by 5.5% (5.1%).
  The 75 real-policy checks are 26.3% off on average (26.4%).
- **What the gaps say.** In 2018 CBO expected 11% less taxed CO2 after ten years, where CBO's newer equations give 16%.
  That accounts for more than four fifths of the gap of that row. Since 2020 CBO's amounts are 26% to 34% below the tax on
  the CO2 that is left, and the calculator takes off 23% to 26%. No document was found that names the rest.

## 2027-01-01 — The four temporary deductions are worked out family by family

Four pages keep a deduction of the July 2025 law after 2028: for tips, for overtime, for people of 65 and over and for
the interest on car loans. Their cost was the claims of 2025, times a growth, times one tax saving per dollar for every
year, from the law of 2025 and the incomes of 2023. `fiscal_model/temporary_deductions.py` now works out each year's
tax of every family without the deduction and with it, on the household file with CBO's people and incomes and the law
of that year, credits included. The law's own amounts and income limits stay in dollars. How much of a tax year arrives
in the next fiscal year now allows for the growth of the claims, as on the other pages. The plan with its ranges, the
outcome and what a second reader found is `planning/lanes/REVIEW_temporary_deductions.md`, and the correction notice is
ERR-2027-003.

- **Scores.** Over ten years tips cost $46.7B ($44.5B before), overtime $97.9B ($96.8B), older people $182.3B ($236.6B)
  and car loans $12.5B ($15.1B). With economic feedback and interest they cost $57.3B ($54.7B), $121.3B ($119.9B),
  $227.1B ($293.7B) and $15.6B ($18.7B). The tax cut of S. 4083 costs $1,522.8B ($1,522.9B), because today's law has the
  same larger car loans until 2028. No other score moved.
- **Why.** The old score for older people kept their average deduction of 2025, although the law takes it away above an
  income that is fixed in dollars. The one for car loans counted claims of full size above $100,000 of income, where the
  law takes $200 off for each $1,000. Tips and overtime cost more because pay rises faster than the tax brackets.
- **"Who pays".** The four tables add up the same families and show 2029, the first year that changes. They showed the
  IRS's income classes of 2022, and a small part of the deductions for older people and car loans went to families above
  $500,000, who cannot have them. The Tax Policy Center gives the highest fifth of families 21% of the deduction for
  tips and 47% of the one for overtime. Here they get 12% and 25%, and both pages say so. Dependents who file their own
  return are no families of their own in the tables, so the 1% that they get is spread over all groups.
- **Comparisons.** Beside CBO's estimates of August 2025 the gap for older people falls from 54.4% to 19.9%, the one for
  tips from 29.2% to 26.1% and the one for overtime from 41.1% to 40.4%. The one for car loans grows from 80.7% to
  83.9%. The 75 real-policy checks are 26.4% off on average (26.8% before), 47 of them within 25% (46), and their median
  is still 16.8%.
- **Assumptions.** Inside each of the Treasury's three bands of income everyone who could claim tips, overtime or car
  loans has the same chance, and every claim the same size. Tips also count in a person's own business, and a car loan
  needs no pay. New car loans are as many each year, and they grow with consumer prices.
- **What got worse.** CBO projects what the four deductions together take off incomes until 2028. The calculator has
  2.1% to 3.0% less, where it had 0.5% to 2.1% less.
- **The methods page** has a part on these four deductions.
- **Still open.** Keeping the deduction for older people costs 20% more here than CBO says, 26% more than the Tax Policy
  Center and 29% more than Tax Foundation. I found no reason. The note on the gap gave one that is gone now, so there is
  a new draft. Two data files of the old method, `marginal_values.csv` and `population_65_plus.csv`, are read by nothing
  any more.

## 2027-01-01 — The carbon taxes are worked out from emissions, with CBO's own model

Two pages put a tax on carbon dioxide (CO2), $50 and $25 a metric ton, rising by 5% a year. Their response to the tax
was set by hand, so that $50 a ton gave about $1.7 trillion. Their base was one typed number for all ten years, every
year had the same amount, and nothing was taken off for lower income and payroll taxes. `fiscal_model/carbon_tax.py`
now follows the Carbon Price Model that CBO published in December 2026: the emissions and energy prices that the
Energy Information Administration (EIA) projects for each year, CBO's equations for the response of three groups, and
the Joint Committee's yearly shares for what other taxes lose. For the sample policy that comes with CBO's model it
gives $992.3B over ten years, and CBO has $992.2B. The plan with its ranges and the outcome is
`planning/lanes/REVIEW_carbon_tax.md`, and the correction notice is ERR-2027-002.

- **Scores.** Over ten years $50 a ton raises $1,684.1B ($1,714.8B before) and $25 a ton $901.6B ($1,066.8B). The
  first raises $117.3B in fiscal year 2026 and $199.6B in 2035, where every year had $171.5B. With economic feedback
  the two raise $2,219.0B ($2,301.9B) and $1,186.4B ($1,432.0B).
- **Why.** There is less to tax: 4.6 billion tons in 2026 and 4.1 billion in 2035, where every year had 5.0 billion.
  The old response took off 45% of the money at $50 a ton and 32% at $25. Now less CO2 takes off 14% and 8%, and lower
  income and payroll taxes take 24% of the rest.
- **Comparisons.** Tax Foundation's estimate of 2019 is now compared on its own years, 2020 to 2029. The calculator
  comes out 7.9% below it (8.6% before), and the row counts as a real-policy check and no longer as a tuned one. Four
  rows join. CBO's tax of $25 a ton in its volume of December 2026 is a real-policy check, and the calculator is 5.1%
  above it. Three designs of the same option in the volume of December 2024 are option checks, and it is 6.8% to 7.8%
  above those. The first of these two volumes shares its emissions, prices and equations with the calculator, so it
  tests the timing and the share for other taxes and little else.
- **The $25 page.** It still has no published score of its own. CBO's tax rises by 5% a year on top of inflation and this
  one by 5% in all, so the page names CBO's figure as the closest and points to the comparison on the Audit page.
- **Averages.** They moved because rows joined. The 50 option checks are 8.8% off on average (8.9% over 47 before),
  and their median is 6.0% (5.6%). The 75 real-policy checks are 26.8% off (27.4% over 73), and their median is 16.8%
  (20.1%). The 11 tuned rows are 10.7% off (10.5% over 12). No comparison runs on other years than its published
  figure any more.
- **Limits.** At least 44 option checks have to be within 25% (42 before), and carbon taxes get a limit of their own,
  9% on average.
- **An assumption and a choice.** Three quarters of a year's tax count in the same fiscal year, which is an
  assumption. CBO's figure for the first year of its 2026 option points to about 65%, and with that the $50 tax would
  raise $1,663.9B. The base follows EIA's case without the limits on power plants, cars and trucks that were repealed
  or eased in 2026.
- **The page.** Its working shows the tax without a response, what less CO2 takes off and what other taxes lose. The
  Methods page has a part on this tax with CBO's equations.
- **Left for later.** The amounts for clean-energy credits that are typed into `climate.py`, and CBO's carbon option
  in its volumes of 2018, 2020 and 2022, which needs EIA's outlooks of those years.
- **Approved.** The owner's merge of pull request 488 approved the note on the gap of the credit for workers without
  children.

## 2027-01-01 — The scores of the credits take CBO's people and incomes of each year

Four proposals are scored family by family: the child credit of 2021, the American Family Act, the larger credit for workers
without children, and the Keep Your Pay Act (S. 4042), which has two such credits. Their families came from the household file
of 2023 with all incomes raised at one rate, CBO's wages per return, and with as many families without children in 2035 as in
2023. They now come from `fiscal_model/microsim/families_by_year.py`, like the tables of the entry below: CBO's numbers of
children, adults and returns, its amount of each kind of income and its shares of the top 1% to 50% of returns. Nothing else
in the method changed. The plan with its ranges and the outcome is
`planning/lanes/REVIEW_families_in_credit_scores.md`, and the correction notice is ERR-2027-001.

- **Scores.** Over ten years the credit for workers without children costs $156.9B ($140.4B before), the child credit of 2021
  $614.6B ($606.2B), the American Family Act $1,476.0B ($1,471.6B) and the Keep Your Pay Act $5,786.0B ($5,770.9B). With
  economic feedback they come to $219.7B ($198.1B), $877.2B ($865.6B), $2,039.7B ($2,033.1B) and $7,580.3B ($7,559.7B). CBO
  expects more adults every year, and low pay that grows more slowly than the average, so more workers qualify.
- **Comparisons.** Five moved. The credit for workers without children is 22.2% over Tax Foundation's figure (8.9% before)
  and, in the version of the 2025 budget, 4.6% over the Treasury's (5.9% under). The child credit of 2021 is 1.0% over Tax
  Foundation (0.5% under), the American Family Act 9.2% over the Tax Policy Center (8.9%), and the Keep Your Pay Act 11.3%
  under Tax Foundation (11.6%). The average of the 73 real-policy checks is 27.4% (27.2%), the median 20.1% (16.8%).
- **"Who pays".** On these four pages the fifths now end where they do on all others, the lowest one at $14,900 of income
  ($13,500 before). It gets 49.0% of the credit for workers without children (35.6%), 18.9% of the child credit of 2021
  (15.1%) and 14.7% of the American Family Act (11.5%). The shares by dollar class moved by 2.1 points at most.
- **Two checks that set nothing.** From 2023 to 2035 CBO expects today's earned income credit to grow by 17.6%. On these
  families it grows by 12.3%, and on the old ones it grew by 8.2%. The White House counted 19 million workers and couples who
  would gain from the budget's credit, and the file now has 19 million as well (17 million before).
- **What the plan got wrong.** All 21 ranges for scores and comparisons held. The plan also said that no fifth would move by
  more than 3 points, and those three did, because of where the fifths end.
- **A new draft note.** The comparison that is now 22.2% off needs a note on its gap. It waits for the owner.
- **Left as it is.** The tax behind these scores has the standard deduction and no other. With all of today's law the child
  credit of 2021 would cost 0.8% more in 2026.
- **Found in a second reading by Gemini 4 Neon High.** The page of the American Family Act ranked families as the Tax Policy
  Center does and counted the taxed part of Social Security twice. Its top fifth gets 2% of the money, where the page said 1%.
  The record beside that comparison took the score of the page, whose law starts a year later than the center's. With CBO's
  amount of today's credit the gap is 8.2% and not 8.0%. The families had lost the column that says which gains are taxed at
  the lower rates, which was worth $0.008B over ten years. The plan has the full list.

## 2027-01-01 — The families behind "Who pays" have CBO's people and incomes of each year

"Who pays", the totals with economic feedback, the second estimates and Build's overlaps take their families from one
household file of 2023. Carrying it to later years had four faults: growth started from CBO's projected 2023 instead of the
IRS's count, the highest incomes grew too little, the number of children grew with tax returns, and deductions grew with
average income. `fiscal_model/microsim/families_by_year.py` now gives each later year CBO's projected numbers of children,
adults under 65, adults of 65 and over and tax returns, CBO's amount of each kind of income, CBO's shares of all income for
the top 1%, 5%, 10%, 25% and 50% of returns, and deductions grown with the income of each class. No score and no comparison
of a score moved. "Who pays" tables, totals with economic feedback, second estimates and Build's overlaps moved. The plan
with its ranges, the checks and the outcome is `planning/lanes/REVIEW_families_of_each_year.md`, and the correction notice
is ERR-2026-060.

- **People and returns.** The file now has 167.2 million returns in 2026, 172.0 million in 2030 and 177.3 million in 2035,
  with 71.5 million children in 2026 and 65.7 million in 2035. The people alone would file 2.4% fewer returns in 2026 and 3.5%
  fewer in 2035, so more of the families without children file, all at one rate. That is an assumption. The top 1% of returns
  hold 23.0% of all income in 2026 (21.7% before) and 22.5% in 2035 (20.7%).
- **"Who pays".** What the families themselves come to for one year moves most for a top rate of 45%, $129.7B of tax ($115.6B
  before), the Millionaires Surtax Act, $222.4B ($205.1B), and the surtax of S. 4083, $232.4B ($216.7B). Ending the SALT cap
  cuts their taxes by $75.2B ($69.6B), and the archived extension of the child credit by $67.6B ($73.5B). People with $1
  million and more have a larger part of nearly every change: 20.0% of the cut of every rate by 5 points (17.4% before) and
  72.8% of ending the SALT cap (68.0%). The lowest tenth of families ends at $1,384 of income in 2026 ($19 before), because
  CBO's number of returns leaves fewer families that file nothing. The sentence on the page that explains it is reworded.
- **Totals with economic feedback.** Five pages moved by more than 0.5%: a 45% top rate to -$1,419.3B (-$1,428.3B before),
  5 points above $1 million to -$616.8B (-$620.9B), the Millionaires Surtax Act to -$1,141.8B (-$1,148.6B), the surtax of
  S. 4083 to -$1,134.6B (-$1,141.1B), and the credit for workers without children to $198.1B ($195.4B). The highest earners
  keep a little less of one more dollar and have more of all pay, so a tax on them lowers work a little more.
- **Build.** The nine overlaps that rest on the file stay within 1.5 points of their old values. The one of a top rate of
  39.6% with ending the SALT cap moves most, to -14.8% (-16.2% before). No label of a proposal changed.
- **What got worse.** Against the Joint Committee's published table for 2026, the average gap on ending the deduction for
  mortgage interest rose from 0.44 to 0.74 share points. The other two checked tables came closer: ending the SALT deduction
  fell from 0.75 to 0.68 points, and today's payroll taxes for 2025 fell from 0.82 to 0.71 points. Today's income tax before
  credits on the household file is now 0.9% over CBO's in 2026 and 2.1% over CBO's in 2035, where it was under CBO's before.
- **What the plan got wrong.** Of 81 ranges, 70 held and 11 were missed: the third and fourth fifths of S. 4083's tax cut,
  the highest fifth of the $40,000 SALT cap (86.71% against 86.7%), the total and top share of the widened investment tax,
  the second fifth of the higher payroll rate, the totals of the Social Security maximum at 90% and of its end, and the
  totals with economic feedback of the surtaxes of two bills and of the credit for workers without children. The plan has a
  measured reason for each.
- **Still open.** Many people told the survey round incomes, so a limit between two fifths can move a million families at
  once. The payroll tables take the pay of 2023, raised with the average wage. The scores of the credits still raised all
  incomes at one rate (see the entry above).
- **A false alarm at New Year.** The check on the age of the IRS's tables counted calendar years, so from January 1, 2027
  it called those of 2023 out of date. The IRS posted them in March 2026 and has posted none for 2024. The check now goes
  by what the IRS has posted, and the tables become stale when those of a later year come out.
- **Found in a review of the code by Gemini 4 Neon High, and corrected before any of this was live.** A score on another
  projection than the one in use got its change in work from the families of the one in use. No page does that. The part of
  its income that a family takes off for tips, overtime and car loans depended on which file it was in, and $0.7 billion of
  $155.8 billion went to families that file no return. No share moved by more than 0.01 points because of these.

## 2026-12-31 — The incomes of each year are CBO's own

Surtaxes, changes of the tax rates on capital gains and all pages on deductions start from the tax returns that the IRS
counted for 2023. Growth from CBO's projection carries them to each later year, and that had two faults. CBO's amounts for
2023 are an estimate, because the last year that its file has as counted is 2022, and the calculator put the growth since that
estimate on the IRS's count. On the returns behind the deductions all income also grew at one rate. Now each year has what CBO
projects for it: the number of returns, the amount of each kind of income, and the shares of all income that the top 1%, 5%,
10%, 25% and 50% of returns have. 23 scores and 50 comparisons moved. The plan with its ranges, the checks and the outcome is
`planning/lanes/REVIEW_incomes_of_each_year.md`, and the correction notice is ERR-2026-059.

- **What decided it.** A check without any published score, made before a score was computed. CBO prints taxable income by tax
  bracket, and returns with CBO's own incomes for the year come about three times closer to it than before. A later check on
  years that are over says the same. With the IRS's own totals and shares for the later year, the method misses the income
  above $1 million, $2 million and $10 million by 1.4% on average, where one rate of growth misses it by 38.4%.
- **The five surtaxes raise 14% to 22% more.** Over ten years 5 points above $1 million raise $504.6B ($414.3B before), 3
  points above $2 million $278.0B ($243.2B), 2 points above $400,000 $411.2B ($353.9B), the Millionaires Surtax Act $935.6B
  ($818.1B) and the surtax of S. 4083 $922.0B ($802.5B). CBO expects the top 1% of returns to have more of all income than the
  calculator had given them. What they gain is mostly business income and pay, which respond less to a tax than capital gains
  do. For the 5 points the tax before anybody responds rises by 11% and what the response takes by 5%, so the score rises by
  22%.
- **Deductions.** The tax cut of S. 4083 costs $1,522.9B ($1,418.8B), because the projection has more returns and more of them
  with an income that the bill frees from tax. Ending the SALT cap costs $1,085.9B ($1,050.6B) and keeping it at $40,000
  $217.7B ($233.0B). Ending the deduction for state and local taxes raises $301.2B ($319.2B) and ending the one for mortgage
  interest $301.3B ($314.2B).
- **The 2017 law.** Extending it costs $3,385.9B ($3,353.1B), without its SALT cap $4,737.3B ($4,695.0B), and its rates alone
  $2,328.7B ($2,293.0B). The other ten pages move by 0.6% or less.
- **Changes of the gains rates typed on Tailor.** From 2026 on, 2 points on all gains raise $90.3B ($95.9B), 5 points above $1
  million $47.2B ($47.7B), and a rate of 39.6% above $1 million costs $151.6B ($151.0B).
- **The option checks** are 8.9% off on average, as before, and 42 of 47 are within 25%, as before. Surtaxes came closer
  (11.5%, before 12.7%), and so did deductions (15.0%, before 15.8%) and the income tax rates (5.6%, before 6.0%). Gains moved
  away (18.6%, before 16.6%). More of the gains now belong to people with a high tax rate, who respond more, so 2 points on
  all gains raise less. The two rows with a rate of 39.6% raise more, because more of the gains lie above $1 million.
- **The real-policy checks** are 27.2% off on average, as before. The two surtaxes among them are 38% under their figures (46%
  and 47% before), and the tax cut of S. 4083 is 1.0% over Tax Foundation's (5.9% under). Ending the SALT cap on today's law
  is 35.7% over Tax Foundation's figure (31.8%). Penn Wharton's two figures for a gains rate of 39.6% are missed by 236% and
  115% (221% and 99.7%), so three rows of 73 now miss by more than their whole figure.
- **Accuracy limits.** The one for income tax rates comes down from 8% to 7% and the one for deductions from 20% to 19%, a
  quarter above their averages and rounded up. The seven checks on gains are 18.6% off on average (16.6% before), which was
  over their limit of 18%. The owner raised it to 24%, by the same rule.
- **A check that got worse.** On these returns today's income tax before credits is now 0.4% to 1.1% over CBO's projection in
  every year from 2023 to 2036. Before, it was between 0.6% under and 0.8% over. The yearly costs of the deductions for state
  and local taxes and for mortgage interest are also further from the official lists, at 21% and 23% under the Joint
  Committee's (16% and 19% before).
- **Beside two open-source models** (Congressional Research Service, R49052). Holding the SALT cap at $10,000 from 2026 to
  2029 raises $129.5B here ($138.9B before), 17% and 21% less than in the two models (11% and 15% before). The other four
  designs move by 0.3% at most before a response.
- **The blind tests** that rest on these incomes moved, and nothing was set because of them. Tax Foundation's option of a 35%
  top rate reads +$311.2B (+$314.0B before), the one of 50% -$2,023.0B (-$2,040.9B), and the one of 30% on gains +$6.4B
  (+$4.5B).
- **What the plan got wrong.** It missed 11 of its 55 ranges for single pages and comparisons, one of three for typed changes
  of the gains rates, and 5 of the 10 other rate checks, which were to move by 0.7% at most and moved by up to 1.5%. The
  largest miss is the 5 points above $1 million, which I had put at $481B at most: I had moved the response as much as the
  tax. The plan also said that "Who pays" keeps its shares, and on the page about S. 4042 the top fifth now has 27.5% of the
  gain (28.4%), because that table adds up parts that each follow their own part of the score. It gave no range for Build's
  overlaps, and three of them move by up to 0.7 points.
- **Corrections on the way.** The records of both comparisons with CBO's option 40 still had figures of their first run, and
  tests hold them now. The record of the 2017 law said that its income-tax part is within 3% of the Budget Lab's in every
  year, where it is within 4%. A statement on how a 24% limit on deductions divides over Penn Wharton's income groups could
  not be worked out again, and is replaced by one that can.
- **What is still off.** The household file, on which "Who pays" rests, has the first of the two faults as well. It comes next
  (`planning/ROADMAP.md`).

## 2026-12-29 — What the income in the household file consists of

"Who pays", the second estimates, the change in work, Build's overlaps and some scores take their families from one file: the
Census Bureau's survey of March 2024, weighted in each class of income to the returns and the total income that the IRS counts
for 2023. What that income consists of was never matched. People report too little of their pensions, benefits, profits and
gains to the survey, and the weights made up for it with wages. Now each class has the IRS's amount of each kind of income, and
from $1 million up every record is made up from the IRS's tables. 18 scores and 24 comparisons moved, more than half of them by
less than 0.2%, and "Who pays" or the total with economic feedback on 14 more pages. The plan with its ranges and the outcome
is `planning/lanes/REVIEW_income_mix.md`, and the correction notice is ERR-2026-058.

- **The file, for 2023.** Wages come to $10,175B ($11,814B before, and $10,211B at the IRS), business income to $1,599B ($845B,
  $1,586B), pensions to $1,359B ($866B, $1,366B), net gains to $955B ($675B, $936B) and taxed Social Security to $525B ($374B,
  $527B). The number of people of 65 and over on returns was not asked for. It rises from 39.8 to 46.2 million, and the IRS
  has 44.3 million.
- **The scores, over ten years.** The 2021 credit for workers without children costs $140.4B ($125.4B before). The file now has more
  people whose only pay is a small business of their own, and about 60% of the added cost goes to them. Keeping the deduction for
  older people costs $236.6B ($222.1B), because with their pensions in the file more of them owe income tax. The 2021 child credit
  costs $606.2B ($616.3B) and the American Family Act's $1,471.6B ($1,485.4B): fewer families with children are left with no
  income at all. The other fourteen move by 1.1% or less.
- **Taxes on high incomes raise more with economic feedback.** People with $1 million or more have about half as much pay as the
  file had given them, so the view counts less lost work: 5 points above $1 million raise $504.5B in it ($485.5B), a top rate of
  45% $1,436.8B ($1,399.1B), and the end of the Social Security maximum $2,382.8B ($2,342.8B). For the 2025 law the view has 0.60%
  more hours of work (0.61%), where CBO has 0.56%.
- **"Who pays".** The lowest fifth gets 35.6% of the credit for workers without children (31.8%), and on the other pages no fifth
  moves by more than 2.4 points. No label on Build changed. The average gap to a published table is smaller in four of the eight:
  3.9 points for ending the SALT cap (4.3), 2.6 for the payments and credits of 2021 (2.8), 3.4 for a higher Social Security
  maximum (3.5) and 0.4 for ending the mortgage deduction (0.5). It is larger for ending the SALT deduction, 0.8 (0.7).
- **The comparisons.** The credit for workers without children is 5.9% under the Treasury's figure (15.8%) and 8.9% over Tax
  Foundation's (2.8% under). The deduction for older people is 54.4% over CBO's (45.0%), the American Family Act 8.9% over the Tax
  Policy Center's (9.9%). The 73 real-policy checks are 27.2% off on average, as before, and 33 of them are within 15% (32). No
  option check and no blind test reads the household file.
- **What the plan got wrong.** 17 of its 96 ranges were missed, and the outcome gives a reason for nearly every one. The
  largest: I had put the credit for workers without children at $131.5B at most.
- **What is still off.** The file has 12 million returns with a profit from the owner's own business, and the IRS 21 million. The
  3.8% tax on investment income comes to $56.0B in it for 2023, against $39.3B at the IRS ($50.8B before), because the file taxes
  all gains, interest and rents. A few returns stand for many: the largest weight is 19 times the survey's (13 times).
- **Corrections on the way.** The gap note on the deduction for older people gave the file's missing pensions as its first reason.
  With the pensions in, the gap grew, so they were no reason for it, and the note says so no more. `docs/METHODOLOGY.md` had an
  out-of-date table of the 2017 law, and the README an out-of-date gap for ending the SALT cap (32%, where it said 40%).
  On the page about S. 4083's tax cut, rounding could leave the return with the largest Social Security benefits out of the
  calculation, on some versions of Python and not on others. It is always counted now, which moves the score by less than $0.01B.

## 2026-12-29 — A classroom exercise on saving Social Security

A new problem set, "How Should We Save Social Security? Taxes, Benefit Cuts or Both", takes the December 2026 exchange
between Jessica Riedl (The New York Times, summarizing her Brookings report of October 2026) and Matt Bruenig (People's
Policy Project) and works through it on the Social Security page. Students compare three measures of the program's finances, set a plan of benefit cuts beside taxing all wages,
sort the claims into facts, choices of measure and value judgments, set each author's plan beside the other and both together,
and build a plan of their own with its values stated first. No score has moved. Every figure the exercise types is worked out again from the page's ledger in
`tests/test_classroom_social_security.py`. Classroom prose now links a list of Social Security options such as
`/social-security?options=A3,B1.2,C1.4`, whose dots and commas the links used to stop at.

## 2026-12-29 — The gains behind a change of the capital gains rates

A change of the tax rates on capital gains starts from the gains and dividends that the IRS counted for 2023. They grew by
5.8% a year from there, as household wealth does. CBO projects them for every year, and its path is another one: $1.8 trillion
for 2026, where the calculator had $1.3 trillion, and less than the calculator had from 2031 on. Now they grow as CBO projects
them. Changes typed on Tailor or put to Ask move, and so do 15 comparisons and, by a little, the five surtax pages. No proposal
page changes the rates on gains. The plan with its ranges and the outcome is `planning/lanes/REVIEW_gains_on_cbo_path.md`, and
the correction notice is ERR-2026-057.

- **Typed changes, over the ten years from 2026.** Two points more on all gains raise $95.9B ($100.6B before), and five points
  more above $1 million raise $47.7B ($55.0B). A rate of 39.6% above $1 million costs $151.0B ($110.6B). By CBO's projection
  gains are high in 2026, and that is the year in which people hold back most of their sales.
- **The surtax pages** raise 0.7% to 1.7% less, because a little more of the income they reach is gains, which respond more than
  pay: the Millionaires Surtax Act $818.1B ($827.7B), the surtax of the Working Americans' Tax Cut Act $802.5B ($816.1B),
  5 points above $1 million $414.3B ($420.3B), 3 points above $2 million $243.2B ($246.3B), and 2 points above $400,000 $353.9B
  ($356.4B).
- **A comparison runs on the gains of its figure's time.** CBO's projections of gains of April 2018, September 2020,
  February 2021 and May 2022 are on file for that. The seven option checks on gains are 16.6% off on average (14.1%). CBO's
  options of 2020, 2022 and 2024 are now 18.8%, 27.6% and 14.5% under their figures (they were 0.9% over, and 16.8% and 7.9%
  under). The calculator is 8.1% over the Treasury's figure of 2024 (15.4%). Penn Wharton's two figures of 2021 are 220.5%
  and 99.7% away (167.5% and 144.2%).
- **Two comparisons leave out early sales.** Before a higher rate people sell sooner, and the calculator counts that. CBO's
  figure of 2018 assumes that nobody can, and the Treasury's proposal of 2021 was to start on the day of its announcement. Without
  such sales the two are 0.1% and 3.0% under their figures. With them they would be 14.9% and 26.6% under. This rule was written
  after the first run had shown the results, and it helps both rows, so the owner decided on it, on December 29. What each
  document says is in the plan's section 8.
- **The averages.** All 47 option checks are 8.9% off on average (8.5%), and 42 of them are within 25% (43). The five on surtaxes
  are 12.7% off (12.6%), and the 73 real-policy checks 27.2% (27.0%). No limit was loosened.
- **A blind test moved as well.** For Tax Foundation's top rate of 30% on gains and dividends the calculator now gives +$4.5B, where
  it gave -$24.8B. Tax Foundation has -$362.5B. Blind tests are recorded and change nothing. The reason for the gap is the same:
  the response grows with the rate, and a rise of ten points then brings in nothing.
- **What stays on household wealth:** the gains that people hold and have not sold, the share of them sold in a year, and gains at
  death. CBO publishes no projection of those.

## 2026-12-29 — The income that a surtax reaches, kind by kind

The five pages on surtaxes start from the income that the IRS counted above a threshold in 2023. All of it grew at one rate
from there, although CBO projects each kind of income, and to 2026 capital gains grow by 69% a return and wages by 12%. The
gains in people's response followed a path of their own. Now each kind grows as CBO projects it, and the response has the
gains that are taxed. Five scores and seven comparisons moved, and no others. The plan with its ranges and the outcome is
`planning/lanes/REVIEW_surtax_incomes_by_kind.md`, and the correction notice is ERR-2026-056.

- **The scores, over ten years.** The Millionaires Surtax Act raises $827.7B ($779.0B before), the surtax of the Working
  Americans' Tax Cut Act $816.1B ($781.3B), 5 points above $1 million $420.3B ($402.6B), 3 points above $2 million $246.3B
  ($235.6B), and 2 points above $400,000 $356.4B ($358.0B).
- **Why they rise by so little.** The tax rises by 2% to 5% before anybody responds, most of it in the first years, and what
  people's response takes off it rises by 1% to 6%. After 2030 gains grow more slowly by CBO's projection than on the old
  path. On the page for 2 points above $400,000 the response takes back a little more than the growth adds. In fiscal 2027
  the four pages that start in 2026 bring in $6B to $23B less than before, and what the scores gain comes after 2028.
- **The comparisons.** The five option checks on surtaxes are 12.6% off on average (12.9% before), and all 47 option checks
  8.5% (8.6%). Five of the seven comparisons came closer to their figures. Two moved away by less than one point, and one of
  those, CBO's surtax of 1 point above the standard deduction, went from just under its figure to 0.7% over it. The surtax
  of the Budget Lab at Yale is 45.4% under (47.4%), and the one of S. 4083 is 45.6% under Tax Foundation's (47.8%).
- **A test on years that are over.** From the IRS's tables for 2021 and 2022 the method misses the income above $1 million,
  $2 million and $10 million that the IRS counted later by 6.9% on average, and one rate for all income by 38.4%. Its
  misses are too high, mostly because of pay: in 2022 returns with $1 million or more had less of it, while all wages rose.
- **What it still misses.** CBO expects the share of all income that the top 1% of returns have to rise by 0.7 points from
  2023 to 2030, and by this method it rises by 0.2. So the scores are probably somewhat low. The pages say so.
- **Other steps of the same change.** The start of the top bracket and the rates below it are those of each year, where they
  were those of 2023. Deductions grow by one factor in every class. A typed threshold on taxable income rises with adjusted
  gross income per return, as on the pages about rates.
- **New on file.** `fiscal_model/data_files/irs_soi/income_by_kind.csv` has seven kinds of income by class for 2021 to 2023,
  from the IRS's Table 1.4, and `cbo_projections_by_date.csv` has the consumer prices that CBO projected in July 2021.
- **In the library** the old way of moving a threshold back to 2023 is gone, and with it the argument `threshold_deflator`
  of the tax policies. No score depended on it any more.

## 2026-12-29 — Two of CBO's designs for itemized deductions join the option checks

CBO's volume of December 2026 has an option that ends all itemized deductions and a version that limits what they are
worth to 22% of their amount. The calculator had scored both before CBO's amounts were opened. Both now stand beside
CBO's figures in the option checks, and no page's score moves. The plan with its expectations and the outcome is
`planning/lanes/REVIEW_option_40_checks.md`.

- **The two checks.** Over fiscal 2027 to 2036 an end to itemized deductions raises $1,183.1B here and $1,242.1B at CBO,
  so the calculator is 4.8% under. The limit raises $397.0B here and $711.2B at CBO, 44.2% under. I found no document that
  explains the second gap, and nothing in the calculation was changed because of it.
- **The averages.** The 47 option checks average 8.6%, after 7.9% over 45. The 45 have not moved. The new pair brings the
  average up, because one of them is a large miss. The four checks on changes to deductions and exclusions average 15.8%,
  after 7.1% over two.
- **Three pages show an error range for the first time.** The site shows one when a kind of policy has option checks of at
  least three designs, and these are the second and the third. The page on a 28% limit for gifts now reads −$142B to
  −$196B around its −$168.8B, the page on mortgage interest −$265B to −$364B around −$314.2B, and the page on state and
  local taxes −$269B to −$370B around −$319.2B.
- **The page on tax-free health insurance** still shows no range, and it now says which two checks use an older method.
- **An accuracy limit.** The checks on GitHub allowed this kind of policy an average gap of 9%, and it is now 15.8%. The
  owner raised the limit to 20% on December 29, a quarter above the average and rounded up, as for the other kinds.

## 2026-12-29 — Each kind of income grows as CBO projects it

The families behind "Who pays" come from a survey of 2023 incomes, which are raised to the year of a table. Until now every
kind of income was raised at the rate of all income on tax returns. CBO projects each kind, and to 2026 capital gains grow by
69% a return and wages by 12%. Two thirds of the gains are on returns of $1 million or more, so the highest incomes grew too
little. Each kind now follows its own path. No score has moved, and none of the comparisons of a score. The plan with its
ranges and the outcome is `planning/lanes/REVIEW_incomes_by_kind.md`, and the correction notice is ERR-2026-055.

- **Taxed Social Security counted twice.** The view with economic feedback sorts households by income to say how much of a
  change they spend. Since December 27 the income on a return has held the taxed part of the benefits already, and all of the
  benefits were added once more. That made 20.7 million households look $18,100 richer on average. They count once now.
- **The tables.** Among equal fifths no share moves by more than 1.4 points, and on 12 of the 21 pages they stay where they
  were. The largest move is on the page with a payroll tax of 13.4%, whose table is for 2035: the middle fifth pays 15.6%
  (14.2% before) and the highest 51.3% (52.1%). In dollar classes, families with $1 million or more pay 59.5% of a Social
  Security tax on pay above $250,000 (61.5%) and get 17.5% of a cut of 5 points in every bracket (18.3%).
- **What a table adds up to before it is scaled to the score.** The surtaxes that reach gains bring in 6% to 11% more in their
  first year, and the top rates of 39.6% and 45%, which don't, 5% less. The second estimate under "Other scoring models" moves with it:
  -$1,021.1B for a surtax of 5 points above $1 million (-$918.2B before) and +$5,394.0B for the cut of 5 points (+$5,530.3B).
- **With economic feedback** no total moves by more than 0.5%.
- **Build.** No measured overlap moves by more than 0.1% of a proposal's amount, and no label of who pays changes.
- **Beside CBO.** The file has $1,608B of gains and dividends in taxable income for 2026 ($1,267B before), and CBO projects
  $1,845B. The rest of the gap comes from the file for 2023, which has 71% of the net gains that the IRS counts. The tax before
  credits is 0.7% to 0.9% under CBO's from 2026 on.
- **The eight published tables.** The three for 2025 and 2026 stay within 0.1 points of where they were. The five older ones
  rest on the incomes of 2023.

## 2026-12-29 — A change of the tax rates comes before the credits and the minimum tax

The calculation behind "Who pays" first worked out a family's tax, with the minimum tax and the credits, and then added what a
change of the rates does to it. So a cut also gave people what the minimum tax takes back, or what a credit had covered
already. The rates now come first, as in the law. No score has moved, and none of the comparisons. The plan with its ranges
and the outcome is `planning/lanes/REVIEW_rates_before_credits.md`, and the correction notice is ERR-2026-054.

- **The cut of 5 points in every bracket.** Its table is worked out from $553.0B for 2026 ($647.9B before), where the score
  has $528.8B. The highest fifth gets 67.5% of the gain (72.0% before), the fourth 21.7% (18.5%) and the middle one 9.1%
  (7.9%).
- **The other pages on rates.** For the cut of 2 points above $50,000 and the top rates of 39.6% and 45%, no fifth moves by
  more than 0.2 points.
- **Work.** A couple on the minimum tax pays its rates on the last dollar, so a cut of the ordinary rates gives it no reason to
  work more. The five-point cut raises hours by 1.0% (1.3% before), and its total with economic feedback is +$7,665.2B
  (+$7,574.1B before).
- **The second estimate**, which is the table's own total for ten years, is +$5,530.3B for that page (+$6,479.0B before) and
  +$1,493.4B for the cut above $50,000 (+$1,527.1B).
- **Build.** Beside an end to the cap on state and local taxes the 39.6% rate loses 14.1% of what it raises (10.4% before).
  The other measured overlaps stay where they were.
- **A check of the score.** Its part for the minimum tax rests on the IRS's tables of returns, and the household file starts
  from a Census survey. For 2026 the minimum tax takes 14.7% of the five-point cut in the score and 14.4% in the file, and 2.1%
  and 2.2% of the cut above $50,000. The score leaves out that a lower tax leaves less for some credits. In the file the child
  credit loses $1.6B of the five-point cut that way. Both pages now say how much.

## 2026-12-29 — "Who pays" on the tax law and the incomes of the year it shows

Twenty-one of the "Who pays" tables are worked out on families from a survey of 2023 incomes, and most of them set the tax
law of 2025 on those incomes. Each now has the incomes and the law of the year it shows, and its income classes are in that
year's dollars. No score has moved, and none of the comparisons of a score. The plan with its ranges and the outcome is
`planning/lanes/REVIEW_who_pays_year.md`, and the correction notice is ERR-2026-053.

- **The tables.** Among equal fifths six of the 21 move by more than a point. The highest fifth gets 85.9% of the gain from
  keeping the $40,000 cap on state and local taxes (91.5% before), pays 85.1% of an end to that deduction (88.1%), and gets
  45.4% of the archived child credit (47.9%).
- **The law of a year.** `fiscal_model/microsim/year_law.py` has CBO's brackets, standard deductions, credits and minimum
  tax for each year, and the rules that began in 2025 and 2026: the higher cap on state and local taxes with its smaller
  amount at high incomes, the limit in the top bracket, the two rules on gifts, and the deduction for people of 65 and over.
- **Held against the income tax itself, for the first time.** The tax before credits is within 1% of CBO's for 2023, 2026,
  2030 and 2035. In every class of income above $50,000 the tax of 2023 is between 0% and 6% over the IRS's. The number of
  returns that itemize is within 1% of CBO's for 2023 and 2026, and about half of CBO's from 2030 on. None of this sets an input.
- **The eight published tables.** The two for 2026 are closer: 0.7 points on average for the deduction for state and local
  taxes (1.6 before) and 0.4 for the one for mortgage interest (1.1). Two older ones are further away: 4.3 for the end of
  the $10,000 cap (3.6) and 0.5 for the 2017 law's rates (0.2). The other four are within 0.1 of where they were.
- **The view with economic feedback.** The change in work comes from the same calculation. A page's total with feedback
  moves by up to $14B over ten years.
- **The second estimate.** The one under "Other scoring models" is now the total of the page's own table, counted for every
  year. It had left out everybody's itemized deductions and used the incomes of 2023.
- **Build.** Its overlaps add up ten years, each with its own law, and move by less than 1% of a proposal's amount. The
  labels of the two pages that end a deduction go from strongly progressive to progressive. Their highest fifth is 23.4 and
  24.5 points above a proportional tax, and the label needs 25. So the Egalitarian starting package no longer ends the
  deduction for state and local taxes. It still passes its target at list prices.

## 2026-12-29 — Pages for ending the deductions for mortgage interest and for state and local taxes

Build listed both proposals at Tax Foundation's figures, and neither had a page. The calculator can work them out on tax
returns now. Over 2026 to 2035 an end to the deduction for state and local taxes raises $319.2B, and an end to the one for
mortgage interest raises $314.2B. The plan with its ranges and the outcome is
`planning/lanes/REVIEW_end_two_deductions.md`.

- **State and local taxes beside published figures.** For calendar 2027 to 2036 the calculator has $298.8B, 44.2% over Tax
  Foundation's $207.2B. The Committee for a Responsible Federal Budget has $350B over ten years, from the Joint Committee's
  list of what the deduction costs. I found no document that says why the two are so far apart.
- **Mortgage interest.** For the same years it has $329.0B, 10.6% under Tax Foundation's $367.9B. With the 2017 law extended,
  the law that Yale's Budget Lab used in June 2025, it has $326.5B for fiscal 2026 to 2035 and Yale has $323B.
- **"Who pays".** Every return in the household file that itemizes now has a chance of a mortgage and an amount of interest,
  from the IRS's table for 2023. In each class of income the result is within a tenth of what the IRS counts. The highest
  fifth pays 88% of the tax on state and local taxes and 87% of the one on mortgage interest.
- **Two more published tables.** The Joint Committee splits both deductions by income for 2026. The average gap is 1.6 and
  1.1 share points. The calculator gives too much of both to the 4.3 million returns at the top.
- **Build.** With one of the deductions gone fewer people itemize, so the other is worth less. Ending both raises 20% less
  than the two pages add up to. The overlaps with the two pages on the SALT cap are measured too.
- **Two of CBO's designs, scored before its amounts were opened.** An end to all itemized deductions raises $1,183.1B over
  fiscal 2027 to 2036, 4.8% under CBO. A limit of 22% on what they are worth raises $397.0B, 44.2% under. I found no
  document that explains the second, and no input was changed for it. Both join the option checks in the next pull request.
- **The averages.** The comparison for state and local taxes joins the real-policy checks. They average 27.1% over 73, after
  26.9% over 72. The 72 have not moved: the new row is a large miss and brings the average up.
- **A sentence on the two SALT cap pages.** How unequal gifts are moves these scores by about 1% at most. The pages said by
  less than 1%.

## 2026-12-29 — Two rules on gifts to charity that began in 2026

Under the law of July 2025 people who itemize deduct only their gifts above 0.5% of income, and people who don't may
deduct up to $1,000 of gifts, couples up to $2,000. The calculator works out who itemizes, and it left both rules out
there. Over 2026 to 2035 ending the cap on state and local taxes now costs +$1,050.6B (+$1,109.5B before), and keeping
the $40,000 cap after 2029 costs +$233.0B (+$265.3B). The plan with its ranges and the outcome is
`planning/lanes/REVIEW_gift_rules.md`, and the correction notice is ERR-2026-052.

- **What changed.** How many itemizers give to charity, and how much, comes from the IRS's table for 2023 by class of
  income. I found no table of how unequal those gifts are. They are taken to be as unequal as the same people's other
  deductions, which is an assumption and moves a page's score by less than 1%. Every calculation that asks who itemizes
  under today's law has both rules now.
- **Other pages.** The Keep Your Pay Act costs +$5,807.0B (+$5,767.1B before), a cut of five points in all rates
  +$6,098.3B (+$6,131.4B), and the tax cut of S. 4083 +$1,419.6B (+$1,416.4B). No other score moves by more than 0.2%.
- **A new comparison.** On its own the floor under gifts raises $62.1B over fiscal 2025 to 2034, and the Joint Committee has
  $63.1B. The $62.1B was worked out and committed before that line was opened. The small gap says less than it seems to:
  the calculator is 20% higher for 2026 to 2029 and 14% lower after that.
- **One comparison got worse.** Ending the mortgage interest deduction raises 10.6% less than Tax Foundation says, where it
  was 0.5% more. The close match had come from two gaps that cancelled, and the audit page said so.
- **Others.** Ending the cap on state and local taxes is 31.8% over Tax Foundation (39.5% before), the Keep Your Pay Act
  11.1% under (11.7%). No comparison on an older law moved. The real-policy checks average 26.9% over 72. They were at
  27.2% over 71, and the 71 are still at 27.2%: the new row brings the average down.
- **Further from the official lists.** For fiscal 2026 to 2030 the deduction for state and local taxes costs 15.6% less here
  than in the Joint Committee's list (3.4% before) and the one for mortgage interest 19.0% less (9.8%). The rules belong
  in the law, so they stay. No document was found that says why the lists are higher, and no input was changed for it.
- **Beside two open-source models.** A SALT cap of $10,000 in 2026 to 2029 raises $138.9B here ($158.6B before). In CRS's
  report Tax-Simulator has $155.4B and Tax-Calculator $163.9B, so this gap grew from at most 3% to 11% and 15%.
- **A gap note.** The approved note on ending the cap named the two rules as left out. It is corrected in place, and the pull
  request quotes the new words.

## 2026-12-29 — Who can claim the child credit and the earned income credit

Both credits ask for a Social Security number that is valid for work, and the calculator took everybody to have one.
Over 2026 to 2035 the American Family Act now costs +$1,485.4B (+$1,462.0B before), and bringing back the child credit of
2021 costs +$616.3B (+$639.0B). The plan with its ranges and the outcome is `planning/lanes/REVIEW_who_can_claim.md`, and
the correction notice is ERR-2026-051.

- **What was wrong.** A child needs a number to bring the child credit since 2018, and so does one parent since 2025. The
  earned income credit asks the worker, the spouse and every child who counts. The calculator had none of these rules.
  So it paid the 2021 credit to families who could not get it. For the American Family Act it was the other way round:
  the bill asks for no number, and these families were taken to have today's credit already.
- **What changed.** The Census survey doesn't ask who has a number. `microsim/work_numbers.py` works it out in three steps:
  nine answers that a published study uses to tell who lives here legally, an assumption that 64% of the rest have no
  number, and the IRS's count of the returns without one. With 50% or 80% in place of 64% the scores of the two credits
  move by less than 1%. The calculator then follows each law's own rule. A child who fails it brings the $500 credit for
  other dependents.
- **Other pages.** The credit for workers without children goes from +$129.0B to +$125.4B, the archived page on the child
  credit of the 2017 law from +$721.0B to +$714.8B, and the Keep Your Pay Act from +$5,751.5B to +$5,767.1B. No other score
  moves by more than 0.2%.
- **Comparisons.** The child credit in the 2025 law is 1.2% over the Joint Committee (4.1% before). The American Family Act
  is 9.9% over the Tax Policy Center (8.1%), which also pays families without a number.
  The credit for workers without children is 2.8% under Tax Foundation (0.1%) and 15.8% under the Treasury (13.5%). The
  real-policy checks still average 27.2% over the same 71, and 31 of them are within 15% (32).
- **One comparison was not on its document's terms.** Tax Foundation's estimate for the 2021 credit counts families without
  a number, which its appendix says. The figure beside it now does too. It is 1.5% over (3.1% under before).
- **Beside what the IRS paid.** For the child credit of 2021 the file gives $217.0B, and the IRS counts $211.8B. No income
  class is off by more than 5% (7% before). For the earned income credit of 2023 it gives $66.2B beside $66.3B, because
  two errors cancel: families with three or more children get 16% too much (20%), and those with one or two 5% too little.
- **The rule itself against official figures.** The House first asked both parents for a number. That comes to $36.4B over
  nine tax years here, and the Joint Committee has $39.2B over ten fiscal years. The rule on the child alone saves $6.3B
  here, where the Joint Committee and CBO expected $12B.
- **Left out.** A Treasury rule of December 23, 2026 ends refunds of both credits for some immigrants who have a number. Two
  lawsuits ask judges to block it. The four credit pages name it with the Treasury's rough size, $0.7B to $2.6B a year.
- **What the plan got wrong.** The lowest fifth of families was expected to get more of the money. It gets 11.5% of the
  American Family Act (12.2% before) and 15.2% of the 2021 credit (15.8%).
- **A note waits for the owner.** The gap to the Treasury's score of the 2025 budget passed 15% again. The White House
  counted 19 million workers and couples who would gain, and the file has 15 million. The record of that comparison
  used to say that the budget does not say how it treats students. The budget restores the credit of 2021, which left most
  of them out.

## 2026-12-29 — Workers without children in the household file

The page on a larger earned income credit for workers without children costs +$129.0B over 2026 to 2035, where it was
+$122.0B. No other score moves by more than 0.2%. The plan with its ranges and the outcome is
`planning/lanes/REVIEW_workers_without_children.md`, and the correction notice is ERR-2026-050.

- **What was wrong.** The families behind the credit pages come from a Census survey that is weighted to the IRS's tax
  returns. That match never asked about workers without children. The IRS has 6.7 million returns that got their credit
  for 2023, and the file had 5.1 million, most of the missing ones below $10,000 of income. It also had 8.9 million
  returns of people whom somebody else claims as a dependent, where the IRS has 7.5 million, and each one too many took
  the place of another return.
- **What changed.** The match now meets both of the IRS's counts by class of income (`microsim/population.py`).
  Dependents who have to file do, and of the others with wages the same share files. No amount of money sets a weight.
- **Other pages.** The Keep Your Pay Act goes from +$5,746.2B to +$5,751.5B. The four pages on the 2025 law's deductions for
  seniors, overtime, tips and car loans move by up to 0.2%, because what a dollar of deduction saves is worked out
  on the same file.
- **Comparisons.** Asked the same question as Tax Foundation, the larger credit comes out 0.1% under its score (5.6%
  before). That is closer than this method can promise. Against the Treasury's score it is 13.5% under (17.9%). The real-policy
  checks average 27.2% over the same 71 (27.3% before), and 32 of them are within 15% (31).
- **A new check, and it got worse.** The larger credit was in force in 2021. The file gives $13.7B for that year, 10% more
  than the $12.4B that the IRS paid. The older file gave $12.6B. One reason is the unemployment pay of 2021, which lowers
  this credit and which a file with the incomes of 2023 cannot show. The older file was close because two errors
  cancelled. The Methods page has the check by age, and the proposal's page says that its cost may be too high.
- **"Who pays".** The lowest fifth of families gets 32% of the larger credit (33% before) and the second fifth 68%. The
  average gap to the published table on the payments and credits of 2021 is 2.9 share points (2.8 before), and to
  Penn Wharton's on a higher Social Security maximum 3.5 (3.4).
- **What the plan got wrong.** The Keep Your Pay Act's part for these workers is +$73.2B, just above its range. The lowest
  fifth's share of the larger credit fell by a point, and the plan expected it to rise.
- **A note came out.** The gap to the Treasury's score is under 15%, so it needs no note any more.
- **Still off.** Families with three or more children get 20% more of the earned income credit than the IRS paid. That is
  next on the roadmap.

## 2026-12-29 — Eight notes on gaps, approved by the owner

No number moves. The Audit page now says why eight comparisons miss by more than 15%: extending the whole 2017 tax
law, its estate tax exemption, the 2025 law's standard deduction, a Social Security maximum at 90% of earnings,
Treasury's 28% corporate rate of 2021, a larger credit for workers without children, the cap on the deduction for
gifts, and the withdrawn repeat of CBO's option on capital gains. The notes were quoted in full in pull requests
452, 454, 459, 462 and 464, and merging those approved them. No note waits for an approval now.

## 2026-12-29 — Quicker answers from the scoring engine

No number moves. A trial export gives the same bytes in all 181 data files, and so does every field of the
131 comparisons.

- **What was slow.** The changes of the last two days had made the engine slower than the live one. On a machine
  with four cores, "Who pays" and the economic view of a change typed into Tailor took 1.3 seconds each time,
  against 0.8 on the live site's code. The first answer after a quiet spell took 2.5 seconds, against 0.8.
- **What changed.** "Who pays" shows three groupings of one proposal, and each worked out the tax of every family
  under both laws again. They share one run now (`distribution_engine.py`). Amounts by filing status are looked
  up in a short list, where a slower function picked them (`microsim/engine.py`). The years for which there is
  data on capital gains were read some 40,000 times for one answer, and are read once
  (`data/capital_gains.py`). Whether a kind of comparison has a locked row is read from the lists of rows, so
  no comparison is worked out for it (`validation/credibility.py`).
- **What it saves.** The tables and the economic view take 0.8 to 0.9 seconds again, and the first answer takes
  about 1.8. What is left above the live code's 0.8 is the option checks on CBO's older projections, which are
  worked out once. An API request for the page on the 39.6% top rate takes 1.9 seconds after a quiet spell, where
  it took 7.2.

## 2026-12-28 — Ending the mortgage interest deduction, worked out on tax returns

One comparison is worked out another way. No proposal's score moves, because the site has no page on this
deduction.

- **What was wrong.** The comparison with Tax Foundation started from $25.0B a year, what the deduction cost in
  2024, and let it grow 3% a year. The law of July 2025 raised the cap on state and local taxes to $40,000 until
  2029. More people itemize under it, and more of them deduct their mortgage interest. The comparison read
  −$245.0B beside −$367.9B, 33% under.
- **What it is now.** Each year is worked out on the tax returns behind the pages on state and local taxes
  (`fiscal_model/mortgage_interest.py`). The IRS says how many itemizers in each class of income have a mortgage
  and what they deduct, and the Census Bureau's housing survey says how unequal their interest is. The
  comparison reads −$369.8B, 0.5% over.
- **The method is not that close.** It is 10% to 16% under the Joint Committee's yearly cost of the deduction for
  fiscal 2026 to 2029 and 5% over it for 2030. Over ten years the two partly cancel. If the 2017 law had
  ended, the cost would come out 30% under the Committee's. No document was found that says why.
- **What the plan got wrong.** Four of its seven checks came out below the range written down before the first run.
  Nothing was changed because of it (`planning/lanes/REVIEW_mortgage_deduction.md`).
- **The averages.** The real-policy checks go from 27.8% to 27.3% on average, over the same 71 comparisons. 31 of
  them are within 15% and 43 within 25%, one more each. The policies worked out without their own figure go from
  41.7% to 39.9%. No proposal is estimated any better for it.

## 2026-12-28 — The relief from the minimum tax, compared inside its law

One comparison is worked out another way. No proposal's score moves.

- **What was wrong.** The 2025 law kept the larger exemptions from the alternative minimum tax (AMT). The
  Joint Committee counted what they cost with the law's lower tax rates in place, and those push many more
  people into this tax. The calculator priced the exemptions alone, as if the rest of the law had ended. It
  had $626B beside the Committee's $1,363B, 54% under.
- **What it is now.** The line is counted on top of the rates, on the same tax returns as the law's other
  lines. It comes to $1,447B, 6% over the Committee.
- **The averages.** The real-policy checks go from 28.4% to 27.8% on average, over the same 71 comparisons.
  30 of them are within 15% and 42 within 25%, one more each. That is because a row is compared with a figure for
  the same thing now. No proposal is estimated any better for it.
- **The archived page.** "Extend the TCJA's AMT relief" prices the relief alone, and its comparison stays 51%
  under CBO. The page says how much of that is the rest of the law: on one set of tax returns the relief
  comes to $456B on its own and to $1,326B inside the law, where CBO has $1,357B.
- **What the plan got wrong.** It expected the new line between 10% under and 3% over the Committee, and the
  relief alone between $480B and $640B. Both came out elsewhere, and nothing was changed because of it
  (`planning/lanes/REVIEW_minimum_tax_inside_law.md`).

## 2026-12-28 — Where the response of capital gains comes from

Two numbers get the right names. Neither changes, and no score, comparison or limit moves.

- **What was wrong.** When the tax on gains rises, people sell less. The calculator uses a lasting elasticity
  of 0.72 at a 22% tax rate and adds another 1.20 in the first year. The site, the README, Ask's note and the
  older app credited both to one study, Dowd, McClelland and Muthitacharoen (2015).
- **The lasting one is the Treasury's.** The study prints 0.72 for the average tax rate in its own data, about
  17%. At 22% its own is 0.98, by the conversion of the Congressional Research Service. The Joint Committee uses
  0.68. The Parameters page now calls the number an agency's and names the report that prints it.
- **The first-year one is an assumption.** The study's 1.2 is the whole response to a rate that changes for one
  year. The calculator adds it to the lasting response in the first year of a change that lasts. The study's
  equation supports about the same size for that case, 5.3% of gains for each point of tax against 5.5% here.
- **Where it is written down.** The sources stand side by side in
  `planning/lanes/REVIEW_gains_response_source.md`, and the correction is ERR-2026-049. A test fails if a text
  credits 0.72 to the study again.

## 2026-12-28 — The document on methods says what the calculator does today

`docs/METHODOLOGY.md` has 227 KB where it had 268. No score, comparison or limit moves.

- **What was wrong.** Its older chapters mixed today's method with every step that led to it: the base of a
  surtax, the response to a tax change, capital gains, gains at death, the older corporate and minimum tax
  methods, the child credit and the premium credits. Some statements had fallen behind. It said that 17
  comparisons were not on the years of their figure, and only the carbon tax is not. It gave a ten-year
  deficit for the February 2024 projection that the code no longer gives, and that was never CBO's. It
  listed four ways in which an income threshold can move, and there are five. It left one of the three
  surtaxes on adjusted gross income out, and it counted the 2017 law among the policies without a response.
- **What it is now.** Those chapters are written anew, shorter and in plain words, from the code as it is. A
  new test, `tests/test_methods_document.py`, works out their figures and lists again.
- **Where the rest went.** The old text is in `planning/METHODOLOGY_RECORD.md` word for word: what each method
  replaced, what was tried and not taken, and what each step did to the scores.
- **What came up.** The response of capital gains, 0.72 at a 22% tax rate, is credited to a study of 2015.
  The Congressional Research Service puts that study at 0.98 at that rate, after its authors corrected a
  coding error, and reports 0.72 for the Treasury. The chapter says so now. The name on the site's pages is
  the next piece of work.

## 2026-12-28 — One short document on accuracy

`docs/VALIDATION.md` lists every comparison with a published estimate again, in 70 KB where it had 337.
No score, comparison or limit moves.

- **What was wrong.** The document mixed today's figures with every step that led to them. Its tables were
  typed, so they fell behind: it had rows for 23 of the 45 option checks, gave 58.3% in one place and 57.5%
  in another for the same average, and said that the view with economic feedback had never been compared
  with a published estimate.
- **What it is now.** A script writes its tables from the comparisons themselves: every option check and
  real-policy check with its source, years, projection, both figures and gap, the kinds of policy that miss
  in one direction, "Who pays" group by group, the blind tests, what the IRS paid to families, and CBO's
  estimates of three laws' effect on the economy. A test fails when a table is not today's, or when a
  comparison is missing or there twice.
- **Where the rest went.** The old text is in `planning/VALIDATION_RECORD.md` word for word, with the long
  chapter on validation from `docs/METHODOLOGY.md`. That document keeps two passages of the old one: the
  yearly amounts of the module on tax breaks beside the Joint Committee's list, and points of CBO's
  practice.
- **One note in plain words.** The note on what Treasury's figure for a 28% corporate rate covers named
  functions of the code. It now says that the figure also counts the tax on companies' foreign income.

## 2026-12-28 — What the older app says about its accuracy

No plan, because no score, no comparison and no table moves. The site's list of corrections covers the site's own pages, and these errors were in the first version of the app, so this entry is their record.

- **What was wrong.** The Streamlit app still runs behind a "moved" banner. Its title said "CBO-Validated Budget Scoring" and its pages said that the scores use CBO's methodology. CBO has checked neither. It called the option checks the genuine test of prediction, where the site says that they are a practice set, because their misses were studied. It pooled all 122 comparisons in one median, the ones tuned to match included. It called a reader's own policy a genuine prediction and set it beside the published score closest to it in size, whatever that was of: a 10% larger defense budget was compared with ending the SALT cap.
- **What it says now.** The kinds of check have the names they have on the site: option checks, real-policy checks, tuned to match, withdrawn. The Methodology page gives an average for each kind and none over all of them, and lists every comparison with its kind. A policy without a published score is compared with none. The words "Excellent" and "Poor" are gone.
- **Two gaps for one proposal.** A result page gave a second gap beside the one in its accuracy card, worked out from the page's ten years and a published figure for other years. The tax on stock buybacks read 83.1% in one place and 115.6% in the other. The second one compares the same years and is the one that stays.
- **Two withdrawn comparisons.** The older app, the API and Ask called the comparisons of two drug proposals reconstructions, although no document prints their figures. They are called withdrawn.
- **Smaller places.** Build called its list prices official. Of its 78 figures 29 come from outside the government and 5 from no document. The PDF of the classroom mode said that the model is calibrated against official scores. `docs/METHODOLOGY.md` and `docs/VALIDATION.md` had the genuine test in the heading of the option checks.
- **What keeps it so.** `tests/test_older_app_wording.py` reads every sentence of the older app and fails when one of the old claims comes back. Another test compares its names for the kinds of check with the site's.
- **The lint skipped a folder.** The rule `data/` in `.gitignore` also covered `fiscal_model/data/`, and ruff leaves out what git ignores, so nothing had checked the four modules there. The rule names the folder at the top of the repository now, the 20 small findings are fixed, and a test compares the folders that CI lints with the Python files there are.
- **Tests that hung on each other.** The API's limit of requests a minute is kept for the whole process, so tests of Ask were refused when enough other tests had asked the API for something in the minute before. Each test starts with an empty count now (`tests/conftest.py`).

## 2026-12-28 — "Who pays" on the payroll tax pages

Plan and outcome: [`planning/lanes/REVIEW_who_pays_payroll.md`](../planning/lanes/REVIEW_who_pays_payroll.md). No score and no comparison moves. The "Who pays" tables of five pages do. ERR-2026-048 is the correction notice.

- **What was wrong.** The tables took wages to be 70% of income at every level and an average return to be one earner. That put about $1.8 trillion of wages on returns above $1 million, where the IRS counted $0.8 trillion for 2023. It also missed people paid just above the Social Security maximum, because an average return in their class has less pay than that, and it could not count the families that pay more.
- **What it does now.** `fiscal_model/pay_by_income.py` takes the tax on each person's pay in the household file: wages, what goes into a retirement plan before tax, and self-employment earnings. For these tables alone the file is weighted again, until every class of income has the wages, the self-employment tax and the extra Medicare tax that the IRS counts for 2023. The investment income tax on active owners goes by the profits of S corporations that the IRS counts in each class.
- **The tables.** If the maximum ended, returns above $1 million would pay 44% of the tax (73% before) and incomes from $200,000 to $500,000 29% (7%). On pay above $250,000 the share above $1 million is 55% (82%), and for a maximum at 90% of earnings 11% (22%). If the rate rose to 13.4%, the lowest fifth of families would pay 0.6% of the increase (2.2%). The table for active owners moves by less than two points in every group. All five say now how many families pay more, from 1% for the tax on owners to 76% for the higher rate.
- **Two more published tables.** The Penn Wharton Budget Model split the tax from raising the maximum to $300,000, and the Treasury today's payroll taxes. The average gaps are 3.4 and 0.8 share points. The calculation puts 15% of the first tax on families between the 80th and the 95th percentile, where Penn Wharton has 26%, and the three pages on the maximum say so. Nothing is set from either table. The "Who pays" calculation is compared with six published tables now, and the gaps to the first four are the same as before.
- **Social Security's own count.** With the new weights 11.0 million people are paid more than the maximum of 2023, with $1,889 billion above it. Social Security counts 10.9 million wage earners and $2,002 billion, self-employed people included.
- **The ranges.** Six of the 21 shares are outside the ranges written down before the first run, none by more than a point. The first run gave two records of the survey about a thousand times their weight, because much of the IRS's pay below $10,000 of income belongs to people whose business lost money. The wages of those two classes are left out of the match since, by a change that the plan had on file before the second run.
- **A chart that lost its sign.** On eight pages the chart by income range cut off the first character of labels such as "+$150,000", and that character says whether people pay more or less. The axis is as wide as its longest label now.
- **New files.** `fiscal_model/data_files/payroll/pay_by_income_2023.csv` (IRS table 1.4, written by `scripts/build_pay_by_income.py` from a public copy with a pinned digest) and `retirement_contributions_2023.csv`, and the two published tables in `data_files/distribution/`.
- **What is still open.** The page on covering state and local workers has no table, because the file doesn't say who is outside Social Security. The household file itself still has too much pay and too little business income at high incomes, and the pages on credits rest on it.

## 2026-12-28 — The children in the household file

Plan and outcome: [`planning/lanes/REVIEW_children_on_returns.md`](../planning/lanes/REVIEW_children_on_returns.md). Thirteen pages and eighteen comparisons move. ERR-2026-047 is the correction notice.

- **What was wrong.** The household file had too few children in families with low incomes. Below $25,000 of income the IRS counts 7.4 million returns with a refunded child credit for 2023, and the file had 4.7 million. Nothing in the match to the IRS's returns asked how many of them have children, and a single parent who lives in somebody else's home counted as a head of household.
- **What it does now.** In every class of income the match also meets the number of returns that take a child credit off their tax and the number that are paid one (IRS table 3.3 for 2023). A head of household is unmarried, has a dependent, and nobody else in the home has more money. Families that file nothing keep as many children as CBO's number for 2023 leaves over.
- **Beside what the IRS paid.** `fiscal_model/validation/household_checks.py` works out three credits under the law of their year and sets them beside the IRS's amounts. The child credit of 2021 is 3% too high in all, and every income group is within 7% of the IRS's figure, where some were 17% off. The earned income credit of 2023 is 3% too high in all, where it was 16% too low. The child credit of 2023 is 3% too high, and the part that is paid out 6% too low, where it was 26% too low. The Methods page has a table of all three. None of these amounts sets a weight. I had read them when I chose the method, so this is no blind test, and they are averaged with nothing.
- **The pages**, over 2026 to 2035. Making the 2021 child credit permanent costs $638.9B ($649.6B before), the larger earned income credit for workers without children $122.0B ($131.0B), and the archived extension of the 2017 child credit $721.0B ($700.6B). The American Family Act's child credit goes from $1,467.6B to $1,461.9B, and the nine others move by less than 1%.
- **The comparisons.** Seven of the eighteen come closer to their published figures, among them the American Family Act (from 8.6% to 8.1% over the Tax Policy Center) and the whole 2017 law (15.7% under CBO). Eleven go further away. The Treasury's estimate of a larger credit for workers without children goes from 11.8% to 17.9% under, and a note on why waits for the owner's approval. The real-policy checks read 28.4% over 71, where they read 28.3%.
- **The ranges.** Two of the thirteen pages and four of the eighteen comparisons are outside the ranges written down before the first run. All of them are about the credit for workers without children, or about calculations that start from the children on the file's tax returns. The file has 10% more of those now, which the plan had overlooked. Nothing was changed because of it.
- **What is still wrong.** The file has 22% too little of the earned income credit for workers without children, because it has 5.1 million such returns and the IRS counts 6.8 million. It gives families with three or more children 20% too much of that credit.
- **"Who pays".** Sixteen of the site's tables move. The lowest fifth of families gets 16% of the 2021 child credit, where the page had 24%, and the second fifth 34%, where it had 26%, because far fewer children are in families that file nothing. The American Family Act, the credit for workers without children, the archived child credit and the Keep Your Pay Act move by two to seven points in one group, and the other eleven by about half a point or less. Beside the four published tables the average gap for the 2017 law's child credit goes from 1.5 to 1.4 share points, and the other three stay where they were (0.2, 2.8 and 3.6).
- **Single parents in 2021.** The law of 2021 took its larger credit away from $75,000 for single filers and $112,500 for heads of household. The calculator had one limit for both. Each has its own now, which takes $1B off ten years.
- **Found on the way.** The page on the Keep Your Pay Act called amounts of the bill and of the law for 2026 "today's", and it now names the year. `docs/METHODOLOGY.md` said that the 2017 law costs $313B in 2026 by this method. The right figure is $294B, because the first one had added the response where it should have taken it off. No score used it. A test had rewritten a data file while others read it, which could fail a run at random, and it writes to a folder of its own now.

## 2026-12-28 — Fewer false alarms before CBO's next projection

No score, comparison or page moves. `scripts/rehearse_new_edition.py` runs the site on a made-up projection a year later than CBO's last one, so that nothing breaks on the day CBO publishes the real one. With its test suite it had begun to report failures that say nothing about that day.

- **The made-up projection** raised the years before the site's first one, and the amounts in the tax law, by 3%. Both stay as they are now, as they would in a real one.
- **Tests that hold a figure of February 2026** say so now, and build their page from 2026. 95 of 7,888 tests failed on the made-up projection before, and 52 of 7,890 do now. 48 of those are texts and figures that have to change on the day, and [`docs/BASELINE_ROLLOVER.md`](BASELINE_ROLLOVER.md) lists them.
- **One failure was a real fault that would have gone live that day.** The tables that split a tariff by country and by tariff started in 2026, whatever year the page started in. On a page that starts in 2027 they would have counted duties from the end of 2026, which the score leaves out. They start with the score now.

## 2026-12-28 — The 2017 tax law, worked out from tax returns

Plan and outcome: [`planning/lanes/REVIEW_law_of_2017_from_returns.md`](../planning/lanes/REVIEW_law_of_2017_from_returns.md). Four archived pages and ten comparisons move. ERR-2026-046 is the correction notice.

- **What was wrong.** The pages on extending the 2017 law repeated what CBO, the Congressional Research Service and Penn Wharton had published for its parts. So the calculator had no estimate of its own for the largest tax law of the last decade, and ten comparisons tested nothing.
- **What it does now.** `fiscal_model/law_of_2017.py` works out the tax on the same returns under the older law and under the 2017 one, in every year, and puts the law's parts in one after another in CBO's order. The returns are the ones behind the SALT pages, the IRS's of 2023. The household file adds the children, and incomes grow with CBO's projection. The estate tax comes from CBO's receipts, as on the other estate pages.
- **The pages**, over 2026 to 2035. Extending the whole law costs $3,350.4B ($3,893.4B before), extending it without the SALT cap $4,692.4B ($5,119.3B), its tax rates alone $2,294.8B ($2,453.6B) and its estate tax exemption $158.3B ($167.0B). With economic feedback they read $4,259.2B, $6,005.3B, $2,770.9B and $203.0B.
- **Beside CBO.** On the years of CBO's estimate the whole law comes out at $2,879.7B, 15.9% lower than CBO's $3,423.0B. No error was found. The Budget Lab at Yale also works from tax returns, and its yearly totals for the income-tax parts from 2028 to 2032 are within 3% of these. CBO's own tables point the same way: the tax after credits goes from $2,333B in 2025, under the 2017 law, to $2,717B in 2026, under the older one. No document found so far says why the official estimate is higher.
- **The ranges.** Three of the four pages and three of the ten comparisons are outside the ranges written down before the first run. The estate page is $8B above its range, and the others are below theirs: the whole law, its rates alone and the 2025 law's standard deduction.
- **The 2025 law's lines.** Six comparisons with the Joint Committee's table use the same method with that law's amounts. The table does not say how its lines were stacked. A first run in the order in which it lists them put the standard deduction 37% under and the end of the exemptions 25% under. Two of the Committee's own estimates show that it had counted the relief from the minimum tax right after the rates. In that order the two are 17.7% and 2.6% under. That was settled after the gaps were known, so these two are no blind test.
- **What counts as a test.** The ten rows went from the tuned group to the real-policy checks. Those read 28.3% over 71 where they read 31.0% over 61, and the tuned ones 10.5% over 12 where they read 8.5% over 22. No other row moved, so both changes come from who is in the group.
- **On the site.** Two of the pages have a table of the law's parts. The one for the whole law has the Congressional Research Service's amounts beside them, with the calculator's for the same years in a column of their own. The Methods page has an entry for the calculation. "Who pays" on the page without the SALT cap weighs its two published tables by what each side costs for one year of incomes. The first fiscal year's money would have given the cap too much weight, because the parts of the law arrive at different speeds.
- **Tables on a phone.** The table of parts was cut off at the right edge, so its figures stand under each part's name there. On the proposal pages, Audit and Changes the headings of such tables slid behind the links to the page's sections. They stop below them now, and the layout check notices if they don't.
- **Lists that had gone stale.** The known biases in `docs/VALIDATION.md` still described payroll scores from before this week, and its count of targets that differ from their document was months old. Both are right now, and tests hold them.
- **Ready for CBO's next projection.** `scripts/rehearse_new_edition.py` puts a made-up projection under the site, and it found two faults that would have shown on the day CBO publishes. The table of parts would have stopped the export once a page's ten years had moved past those of the published figures. The view with economic feedback would have gone missing, without a word, from the page on ending 100% bonus depreciation, because it reads the GDP of 2023 and the next tables will begin in 2024. Both are fixed, no figure moves, and the rehearsal now lists whatever the export leaves out and fails if there is anything.

## 2026-12-28 — One calculation of economic feedback, and no second one in the library

No score, no total with economic feedback and no comparison moves. The Python library had a second engine that no page used, and it is gone.

- **What it was.** `score_policy(dynamic=True)` ran `EconomicModel`, with multipliers and elasticities that were round figures of its own. For 2.6 points more on income above $400,000 it gave -$397.3B where the site shows -$624.9B, because it lost twice as much revenue and counted no interest. The site, the API and Ask stopped using it in September 2026.
- **What a caller gets now.** `score_policy`, `score_package` and `quick_score` give the conventional score, and `dynamic=True` stops with a message that names `fiscal_model.dynamic_view.run_dynamic_view(policy, result)`. An import of `EconomicModel`, `DynamicEffects`, `EconomicConditions` or `policy_to_scenario` stops with a message of the same kind. A result has no `dynamic_effects` any more, and `BudgetReport` prints no economic lines, because they were that engine's.
- **`policy_to_scenario`.** This older step from a score to a macro model booked every change as receipts unless the policy's type had the word "spending" in its name. A change in the defense budget reached the model as a tax. Only the generational pilot in `compare_policy_models`, which is off by default, still used it. It now takes the step that every page uses, `build_macro_scenario`.
- **In the older app.** Its spending form had a "Fiscal multiplier" slider that changed no number on the page since September. The slider is gone, and so are the multipliers in the descriptions of its programs, which the view does not use.
- **`scripts/batch_score.py --dynamic`** gives the total that the site shows.
- **Tests.** Those of the removed engine went with it. The rule they held, that a rate which few people pay changes the work of few people, is now tested on the view. The timing test of all pages gave another answer when it ran alone, because the first run works out every household's tax. It now times the second run, with a limit of 2 seconds in place of 5.

## 2026-12-28 — The view with economic feedback, from CBO's published estimates

Plan and outcome: [`planning/lanes/REVIEW_economic_feedback.md`](../planning/lanes/REVIEW_economic_feedback.md). The second figure of all 73 pages moves, the total with economic feedback. No score and no comparison does. ERR-2026-045 is the correction notice.

- **What was wrong.** Three numbers behind the view had no source: 25 cents of tax on each extra dollar of output, 4% interest on added debt, and an economy of $28 trillion in every year. The view showed that more borrowing raises interest rates and left out what that costs on the debt that is there anyway, which is $441B in CBO's estimate for the 2025 law as the House passed it. Nobody in it worked more or less, and a dollar of tax cut added as much to demand whoever got it.
- **What it does now.** It follows a proposal by quarter through demand, work, interest rates, investment and the budget. The responses are ones that CBO printed, each with its document and page in `fiscal_model/data_files/economic_feedback/published_responses.csv`. The one part that is the calculator's own is what a different cost of capital does to companies, on three pages. The total is the score, less revenue feedback, plus interest on existing debt, plus interest on added debt. The third part is new.
- **Work.** For 22 pages the household file gives each worker's tax rate under both laws, by the definitions in a CBO paper of June 2026. The changes in tax rates that CBO prints for the 2025 law give 0.60% more work by this step, and CBO prints 0.56%. Two pages on the 2017 law take CBO's own estimate for it. On 38 pages the change in work can't be worked out, so they count none and say so. On the page about Social Security for new state and local workers it is zero, because nobody keeps more or less of another dollar in the job they have.
- **Tariffs.** The ten pages use CBO's own estimate of June 2025, in proportion to what a tariff raises. It holds the interest on existing debt already, and it gives no number for jobs or interest rates, so those pages show none.
- **Beside three of CBO's own estimates.** For each law CBO prints what the economy does to the budget. It adds $356B to the deficit under the 2025 law (here $216B), takes $461B off under the 2017 law (here $143B) and takes $242B off under the spending caps of 2023 (here $420B). The older version had $195B off, $201B off and $343B added, so two of its three signs were wrong. It was closer for the 2017 law, 56% away, because it returned too little revenue and left out the interest. The signs agree now and the amounts are 39%, 69% and 74% away. The estimates were read before the method was written, and no step was changed because of them, so they show how far off the view is and are no blind test.
- **What I can't explain.** Interest comes out close to CBO's for the 2025 law and about twice as large for the two older ones. The economy returns 2.7 times as much revenue as in CBO's estimate for the 2025 law.
- **The pages**, over 2026 to 2035 and with economic feedback. A 39.6% top rate lowers the deficit by $624.9B ($578.4B before) and a 28% corporate rate by $1,026.4B ($852.5B). Extending the 2017 law adds $4,964.6B ($4,441.4B). A 10% tariff on all imports lowers the deficit by $2,570.9B ($2,707.8B). The totals are now 1.08 to 1.44 times the scores (0.95 to 1.21 before).
- **The ranges.** 59 of the 73 totals are inside the ranges written down before the first run. The other 14 are above theirs, none by more than half of the range's width, and I found no error behind them.
- **On the site.** The proposal pages, Tailor, the classroom lab and the downloads have a line for interest on existing debt, and each proposal page says in two sentences what it takes for spending and for work. Methods has the table beside CBO. The view is called a scenario and not a figure to quote as a score. Saved versions keep the two lines they had.
- **In the API** the fields `interest_on_existing_debt` and `dynamic_assumptions` are new. The model behind the view is called `cbo_responses` and no longer `frbus_lite`. That one's label said it was calibrated to the Federal Reserve's model, and I found no source for the claim. A saved link from the older app that names the old one works for a conventional score.
- **The list of parameters** has 27 new entries with their pages and loses the five that had no source.
- **The older app, Ask and the classroom** use the same calculation. Two exercises, on paying for spending with debt and on the 2017 law, have new texts and answers.
- **CBO's next projection** needs two inputs of this view, and [the steps](BASELINE_ROLLOVER.md) name them.

## 2026-12-28 — Pay above the Social Security maximum, from CBO's own projection

Plan and outcome: [`planning/lanes/REVIEW_pay_above_maximum.md`](../planning/lanes/REVIEW_pay_above_maximum.md). Four pages and three comparisons move, and nothing else does. ERR-2026-044 is the correction notice.

- **What was wrong.** Three proposals tax pay above the Social Security maximum ($184,500 in 2026), and the calculator had too little of it. It used Social Security's 2025 table of workers by wages alone. The table leaves out what self-employed people earn, which was $304B above the maximum in 2023. The calculator also kept that year's spread of pay in every later year, while CBO expects high pay to grow faster than the rest.
- **What it does now.** CBO prints the share of covered earnings below the maximum for every year of its long-term projections. That share sets the pay above the maximum: $2,273B in 2026 and $3,529B in 2036, where the calculator had $2,023B and $2,947B. Social Security's table only says how that pay is spread over higher levels. The self-employed are taken to be spread like wage earners, which is an assumption.
- **The pages**, over 2026 to 2035. Ending the maximum raises $2,003.8B ($1,714.8B before), a tax above $250,000 $1,745.1B ($1,491.4B) and a maximum at 90% of earnings $1,022.5B ($875.1B). A rate of 13.4%, which falls on pay below the maximum, goes from $394.0B to $394.5B. All are inside the ranges I had written down before, and so are the comparisons.
- **All three comparisons moved away from CBO**, as the plan had said they would. Ending the maximum goes from 6.1% under to 10.4% over, a tax above $250,000 from 5.9% under to 9.5% over, and the maximum at 90% of earnings from 13.0% to 31.3% over.
- **Why I made the change anyway.** How much pay is taxed is the part that can be checked. The tax on the pay below the maximum now gives CBO's own Social Security receipts back to within about 1% in every year. The older amount was too small, and the smaller gaps came from two errors that offset each other: too little pay to tax, and too little taken off the tax.
- **What is left to explain.** On the pay that CBO itself projects, its amounts for ending the maximum leave 59.5% of the new tax in the second year and 52.4% in the tenth. For the maximum at 90% of earnings they leave 62.6% and 51.1%. The calculator keeps 60% and 72% to 74%. CBO does not print what it takes off or say why that would grow, and I did not set the response to match. Its first years are also about half as large as the calculator's. The three pages say both.
- **The averages.** Real-policy checks go from 30.6% to 31.0%, with 24 of 61 within 15% (was 25) and 32 within 25% (was 33). The amounts left out one at a time go from 40.1% to 41.5% over 18. No option check moves, because every payroll tax among them falls on all wages, and no accuracy limit changes.
- **The cross-check with two open-source models.** For ending the maximum the calculator is 16.6% below Tax-Simulator after responses (28.6% before) and 22.8% above Tax-Calculator before any response (5.0% before). It has 19% to 21% more pay to tax than the two models. Accuracy says so.
- **Build.** Three of the five starting packages end the maximum, so their totals in the calculator's own scores move with it.
- **The reasons for the gaps.** The maximum at 90% of earnings is past 15% again. The new note on it is a draft until the owner approves it.
- **The methods document.** Four rows of its table of comparisons still had figures of earlier methods: the three for the Social Security maximum and the Keep Your Pay Act. They are today's now. Two new tests hold that table and the one with an amount left out at a time.
- **CBO's next projection** needs its own share. The long-term file came out some weeks after the projection in 2024 and 2025, so [the steps](BASELINE_ROLLOVER.md) say to name the last one until the new one is there.

## 2026-12-28 — The income above a threshold, from CBO's own tax brackets

Plan and outcome: [`planning/lanes/REVIEW_income_above_threshold.md`](../planning/lanes/REVIEW_income_above_threshold.md). Five pages and twelve comparisons move, and so does any change of the income tax rates in Tailor and Ask. Nothing else does. ERR-2026-043 is the correction notice.

- **What was wrong.** A change of an income tax rate is worth its points times the income above the threshold. The calculator picked tax returns by their total income and then set their taxable income against the threshold, which counted $1,479B above $400,000 in 2023. The IRS's returns have $1,605B. It also let the income of 2023 grow at the one rate of all taxable income, 69% by 2035. CBO has the income of the top bracket growing by 91% and that of the three brackets below it by 93% to 112%, because incomes rise faster than the brackets do.
- **What it does now.** CBO publishes the income in each of the seven brackets for every year, and those amounts set the base. Tax returns only say how the income of one bracket is spread, for a threshold that lies inside it. They are the returns behind the minimum tax, multiplied by one factor per bracket and year so that they add up to CBO's. For 2023, the year they are from, they come within 5% of CBO in six brackets and 8% in the top one without any factor. The same returns say, year by year, who is in the top bracket and responds more strongly.
- **The pages**, over 2026 to 2035. A 39.6% top rate raises $513.5B ($432.8B before) and a 45% one $1,149.0B ($961.1B). The two-point cut costs $1,596.2B ($1,491.3B) and the five-point cut $6,131.4B ($5,992.5B). The Keep Your Pay Act costs $5,736.2B ($5,837.4B), because its higher rates raise more.
- **Five comparisons came closer and seven moved away**, by 3.5 points at most. The largest steps: Treasury's 39.6% proposal from 40.0% to 30.5% under, one more point on every rate in CBO's 2024 volume from 11.0% to 6.9% under and in its 2022 volume from 7.6% to 3.5% under, two more points on the top four brackets in the 2024 volume from 8.6% to 4.4% under and in the 2022 volume from 1.4% to 4.9% over, and the whole Keep Your Pay Act from 10.6% to 12.1% under Tax Foundation.
- **The averages.** Option checks go from 8.3% to 7.9%, with 40 of 45 within 15% and 42 within 25%, as before. The eleven on income tax rates go from 7.8% to 6.0%. Real-policy checks go from 30.5% to 30.6%.
- **The ranges are no evidence for the method.** All five pages and eleven comparisons are inside the ranges written down before the first run, but I had worked the method out by hand before I wrote them, and the plan says so. It missed the twelfth comparison, the whole Keep Your Pay Act.
- **What stays open at the top.** CBO's volume of December 2026 has two more points on the two highest brackets raising $353.3B over 2027 to 2036, and the calculator has $449.2B, 27% more. For one more point in the volumes of 2018 and 2020 the two are within 2% of each other. CBO's page on the option does not say what changed. The pages on the two top rates say that estimates for the top brackets may be too high.
- **Treasury's proposal by year.** On the law of early 2024 the rate reaches much less income once the 2017 law ends. For 2027 to 2034 the calculator has $144.3B before anyone responds and before the minimum tax, where Treasury has $139.3B. It starts 12% above Treasury's amount in 2027 and ends 1% below it. Before this change every one of those years was within 6%.
- **A typed threshold** still rises with incomes. It follows total income per tax return now, as the returns do, so about the same share of people stays above it. $400,000 is $476,000 in 2026 and $617,000 in 2035. It followed taxable income, which the deductions of the 2025 law hold down for four years.
- **The cross-check with two open-source models.** For a 39.6% top rate the calculator had 8.7% less than Tax-Simulator and 6.3% less than Tax-Calculator, before any response. It has 6.4% and 9.2% more now. For two points off every rate it is 0.3% and 2.8% above them (1.4% below and 1.1% above before).
- **Show the working** on the four pages about rates has the first year's numbers: how many tax returns are above the threshold, their income above it, and what the points come to. The older app shows the same.
- **The accuracy limits** get tighter, from 15% to 10% for the average of all option checks and from 10% to 8% for income tax rates. None was loosened.
- **The blind tests** are recorded and never used to fix the model. Two of the three are about the top rate, so they moved with it. The cut to 35% is 49.8% under Tax Foundation (57.8% before) and the rise to 50% is 27.3% over (6.9% before), and the average of the three goes from 52.6% to 56.8%. The calculator has $157.0B for each point of the top rate, up or down. Tax Foundation has $312.7B a point for the cut and $123.4B a point for the rise, and its pages do not say why. The Accuracy page says so.
- **The reasons for the gaps.** The approved note on Treasury's proposal keeps its three reasons, with new amounts. The approved notes on the two blind tests are corrected as well.

## 2026-12-28 — When the tax above the Social Security maximum is paid

Plan and outcome: [`planning/lanes/REVIEW_payroll_arrival.md`](../planning/lanes/REVIEW_payroll_arrival.md). Five pages and four comparisons move, and nothing else does. ERR-2026-042 is the correction notice.

- **What was wrong.** The Social Security maximum ($184,500 in 2026) counts pay from January on. Somebody who earns $300,000 passes it in August, and somebody who earns $240,000 in October, after the fiscal year has ended. The calculator counted nine months of a year's tax in the first fiscal year, as for a tax on every paycheck, and the whole calendar year in every later one.
- **What it does now.** Pay is taken to be even over the year. By the end of September a worker has been paid three quarters of it, and Social Security's table of wages says how much of that lies above the maximum. 58% of a year's tax above the maximum falls in its own fiscal year, 56% of the tax between the maximum and the level that covers 90% of wages, and 78% of the tax below the maximum. The rest falls in the next fiscal year, as for the income tax. A tax on all wages keeps its nine months.
- **The pages**, over 2026 to 2035. Ending the maximum raises $1,714.8B ($1,766.2B before), a tax above $250,000 $1,491.4B ($1,552.5B), a maximum at 90% of wages $875.1B ($902.8B), and a rate of 13.4%, which falls on pay below the maximum, $394.0B ($390.6B). New state and local workers stay at $130.6B. All five are inside the ranges I had written down before.
- **Two comparisons moved away and one came closer.** Ending the maximum is 6.1% under CBO (3.3% before) and a tax above $250,000 5.9% under (2.1%). They had been close partly because the first year was too high. The maximum at 90% of wages is 13.0% over (16.5%). New state and local workers stay at 0.9% under.
- **The averages.** Real-policy checks stay at 30.5%, with 25 of 61 within 15% (was 24). No option check moves, because every payroll tax among them falls on all wages. No accuracy limit changes.
- **What is still open.** CBO's first years are lower still, by at least 40%. Its options for a tax on all wages start slowly too, so the maximum is not the whole reason. A delay of a quarter would fit CBO's figures, but I found no document that describes one, and the calculator has none.
- **What the later years show.** For ending the maximum and for a tax above $250,000, the nine years after the first come to 8% less than CBO's. The table of wages leaves out self-employment and keeps the shape it had in 2025. The roadmap has both.
- **The cross-check with two open-source models.** The figure beside Tax-Calculator, which counts calendar years, had nine months of the first one. With all twelve the calculator is 5.0% larger before any response (2.8% before). After responses it is 28.6% smaller than Tax-Simulator (26.5% before). The payroll tax alone is 1.5% above Tax-Simulator's and 3.6% above Tax-Calculator's, each on that model's own years. Accuracy set one figure beside both.
- **The reasons for the gaps.** The draft note on the maximum at 90% of wages comes out, because the comparison is within 15% now.
- **"Who pays"** on the three pages above the maximum describes 2026 now, where it had fiscal 2027. The calculator works out the tax for each calendar year, so the first one is whole. The shares are the same.
- **Show the working** on the five pages has words of its own: the tax for each calendar year, what arrives after the last September, and what other taxes lose. It lists the assumption that pay is even over the year.

## 2026-12-28 — What a payroll tax costs in other taxes

Plan and outcome: [`planning/lanes/REVIEW_payroll_offset.md`](../planning/lanes/REVIEW_payroll_offset.md). Five pages and twelve comparisons move, and nothing else does. ERR-2026-041 is the correction notice.

- **What was wrong.** A payroll tax lowers what other taxes collect. Employers pass their half on as lower pay, and some pay moves into benefits that are not taxed. The calculator worked that loss out with one typed-in tax rate, 31%, for everybody and every year. People above the Social Security maximum have a higher rate on their last dollar. People above a new, higher maximum owe a fixed amount, and the rule had them move pay to avoid it all the same. And on the two pages that start from the Social Security actuaries' amounts, it took off Social Security tax that those amounts already leave out.
- **What it does now.** The loss comes from the tax rates of the people who pay the new tax, in each year and under the law of the projection. For a tax on all wages they are CBO's own rates. For a tax that starts or stops at the Social Security maximum, the income tax comes from the calculator's tax returns, each person's wages from the household file, and the weights from Social Security's table of wages. For the wages of everybody, that calculation comes within about half a point of CBO's rate.
- **The pages**, over 2026 to 2035. Ending the maximum raises $1,766.2B ($2,023.4B before), a tax above $250,000 $1,552.5B ($1,794.7B), a maximum at 90% of wages $902.8B ($835.8B), new state and local workers $130.6B ($110.2B), and a rate of 13.4% $390.6B ($349.8B). A new payroll tax of 1% typed into Ask goes from $1,447.5B to $1,438.7B.
- **Who owes the tax.** CBO's options of 2018 and 2020 split a higher Medicare tax between employers and employees. Four comparisons ran it as a tax that employees pay in full. They follow CBO's pages now and go from 12% to 15% over to 3% to 5% under. The change was registered in one commit and first scored in the next.
- **Eleven comparisons came closer and one moved away.** Ending the maximum is 3.3% under CBO (10.9% over before), a tax above $250,000 2.1% under (17.1% over), and new state and local workers 0.9% under (16.5% under). The maximum at 90% of wages is 16.5% over (10.5% before). People above the new maximum owe more than half of that tax, and none of it on their next dollar, so leaving out their response is right and the gap stands.
- **Two of the close totals are partly two differences that cancel.** For ending the maximum and for a tax above $250,000, the calculator has more than twice CBO's amount in the first year, because pay passes the maximum late in the calendar year. In every later year it has less than CBO, 7% and 5% on average. The pages say so.
- **The averages.** Option checks go from 9.3% to 8.3%, with 40 of 45 within 15% (was 39) and 42 within 25%, as before. The payroll taxes among them go from 10.7% to 5.0%. Real-policy checks go from 31.0% to 30.5%, with 24 of 61 within 15% (was 23). I could work out most of this before the first run, so it is no evidence for the method. All five pages and all twelve comparisons are inside the ranges I had written down.
- **The option checks' average is now below the one of the rows tuned to match**, 8.3% and 8.5%. Nothing leaked from one to the other. Two rows on foreign income, set from a figure that was replaced, and five parts of the 2017 law, tuned as one total, make up three quarters of the tuned average. The typical row is 5.9% off among the option checks and 4.3% among the tuned ones. A test compared the two averages. It compares the typical rows now, as another one has since the change to older projections.
- **What I could not check.** CBO takes such a loss off its own figures and does not print its size. Its December 2026 volume points to a table without it, and that table has only the years 2056 and 2100.
- **The cross-check with two open-source models.** After responses, the calculator is 26.5% below Tax-Simulator for ending the maximum (15.8% before). It counts 40% of the new tax as lost, Tax-Simulator 15% and Tax-Calculator 1%. Before any response the three are within 5% of each other.
- **The reasons for the gaps.** Three approved notes came out, because their comparisons are within 15% now. A new one on the maximum at 90% of wages is a draft until the owner approves it.
- **The accuracy limit** for payroll taxes gets tighter, from 14% to 7%. None was loosened.
- **The household file** has one more column, the wages of the second spouse, from the same Census survey. No score that reads the file moves.
- **What is next.** When the tax above the maximum arrives, which is the reason for the first year. The roadmap has it first.

## 2026-12-28 — Older options on the incomes CBO projected at the time

Plan and outcome: [`planning/lanes/REVIEW_older_projections.md`](../planning/lanes/REVIEW_older_projections.md). 17 comparisons move. Three Social Security pages move by 0.01% and no other page does. ERR-2026-040 is the correction notice.

- **What was wrong.** 16 of the option checks are with CBO's options of 2018, 2020 and 2022 on income tax rates, surtaxes and payroll taxes, and one is with the House's surcharge of 2021. The published figures rest on what CBO projected then. The calculator ran them on wages and incomes from 2024, after the inflation of 2021 to 2023, and filled in the years before at one growth rate. Its scores were 1% to 19% larger for that reason.
- **What they run on now.** Wages come from the projection of the time, year by year. CBO's incomes of the time are not on file, so each year's income is the one in its 2024 projection times the growth of the economy the older projection had, over the growth the 2024 one has. The amounts in the law move the same way with prices. The corporate options in the same volumes have had the receipts of their time since September.
- **The averages.** Option checks go from 11.8% to 9.3%, with 39 of 45 within 15% (was 34) and 42 within 25% (was 39). Rate changes go from 13.0% to 7.8%, payroll taxes from 18.6% to 10.7%, and surtaxes from 11.6% to 12.9%. Most of the 17 were too high, and lower incomes bring them down, so I had expected this. It is no evidence for the method.
- **Closer and further.** 14 of the 17 came closer. The largest step is on CBO's 2020 option of one more point on the top four brackets, from 25.4% to 5.3% over. Three moved away: the House's surcharge (40.9% to 47.9% under), one more point on every rate in 2022 (5.6% to 7.6% under) and a 2% surtax in 2022 (0.6% to 2.0% under).
- **One result missed its range at first.** The House's surcharge came out 55.6% under, where I expected 44% to 52%. The run had put its incomes on the older projection and left people's response on gains on 2024's. I wrote the correction into the plan before I ran it again. All 17 are inside their range now.
- **A check with CBO's own tables.** One more point on every rate raises 1% of taxable income before anybody responds. CBO's 2024 score is 12.4% below that amount. Its 2020 score is 25.1% below it on the incomes of 2024, and 13.1% on the incomes of its own time.
- **Payroll taxes read today's wages.** The Social Security pages and a payroll tax typed into Ask read CBO's wages of February 2024, while the rest of the site runs on February 2026's. They follow the site's projection now, and will move with it when CBO publishes the next one. A new payroll tax of 1% typed into Ask goes from $1,432.3B to $1,447.5B.
- **The pages' error ranges.** The one on the 39.6% top rate narrows from 13.0% to 7.8%, and so does the one on a rise in income tax rates in Tailor. The one on the three surtax pages widens from 11.6% to 12.9%.
- **The reasons for the gaps.** Four approved notes came out, because their comparisons are within 15% now. Three are corrected. The one on CBO's two-point Medicare option of 2020 names how CBO splits the tax between employers and employees, the one on the House's surcharge has the new amounts, and the one on CBO's 2022 option on capital gains says which part of the older projection is missing.
- **The accuracy limits** get tighter for rate changes (16% to 10%), for payroll taxes (24% to 14%) and for the number of option checks within 25% (38 to 41). None was loosened. One test asks that the option checks are more than twice as far off as the tuned comparisons, as a sign that nothing tuned has slipped in. It compares medians now (7.7% and 1.8%), because the averages are 9.3% and 4.9%.
- **What is next.** CBO splits its Medicare options of 2018 and 2020 between employers and employees, and four option checks price them as a tax that employees pay in full. The roadmap has that first.

## 2026-12-28 — Comparisons on the years of their published figure

Plan and outcome: [`planning/lanes/REVIEW_comparison_years.md`](../planning/lanes/REVIEW_comparison_years.md). No score on a proposal page moves. Eleven comparisons change their years, and one is withdrawn. ERR-2026-039 is the correction notice.

- **What was wrong.** A comparison sets the calculator's ten-year score beside a published one. For twelve of them the published figure covers another ten years, so part of each gap was the years. Three of the twelve did not record the years of their figure, and no test could see them.
- **What they run on now.** The ten years of the figure. One more point on every rate also takes the projection that the two other alternatives of the same CBO option have here. Treasury's 28% corporate rate takes the receipts that CBO expected in February 2021, its last projection before Treasury's budget book.
- **Penn Wharton's two scores of a 39.6% rate on capital gains** had a typed-in $100 billion of gains a year, without a source. They read the IRS's amounts now, $638.6 billion in 2023, and they fit worse. With today's step-up the calculator is 167.5% over (it was 43.4% under), and with gains taxed at death 144.2% over (74.6% under). On those amounts it has people hold back more sales in the first two years than Penn Wharton does, and raises more after that where gains are taxed at death.
- **The budget caps of 2023** went from 12.2% to 17.5% under on their own years, because the law sets a larger cut for 2025 than the first year's cut with 2% growth. CBO prints the budget authority for each year. The comparison starts from that now, as the one for the infrastructure law has since September, and is 2.5% under. I made this change after a result had got worse, so it was registered in a commit of its own before it was run, and the 17.5% stays on the record.
- **One comparison is withdrawn.** Two more points on capital gains, from CBO's volume of 2018, is an option check as well. On the same gains and the same years the two would be one calculation counted twice. Its gap was 16.9%.
- **The averages.** Option checks go from 12.5% to 11.8%, with 34 of 45 within 15% (was 33) and 39 within 25%, as before. Real-policy checks go from 27.1% over 62 to 31.0% over 61. Three of those miss by more than their whole figure, and without the three the average is 25.2%. Accuracy names them now. The tuned ones go from 8.3% to 8.5%.
- **One amount left out at a time.** The average goes from 28.0% over 19 to 40.8% over 18. Without Penn Wharton's two it is 26.4%.
- **Two results are outside the range** that the plan gave before the first run. One more point on every rate is 5.6% under CBO's figure (23.4% over before), where I expected 9% to 15% under. Repeal of the corporate minimum tax, a tuned row, is 3.0% over, where I expected no change from 0.2%.
- **Same years, another question.** CBO counts the 2017 law's AMT relief inside a full extension of the law, whose lower rates push more people into the AMT, and the calculator scores the relief alone. The page, Compare and Accuracy say now that the two do not cover the same policy. The Joint Committee's row for the 2025 law has the same note.
- **The others.** Treasury's 28% corporate rate goes from 11.4% over to 23.8% under, the 2017 law's AMT relief from 42.8% to 50.7% under, the insulin cap for everybody from 39.0% to 46.6% under, and the 2017 child credit from 1.1% over to 9.6% under. The end of the mortgage deduction stays at 33.4%, and the 2021 child credit on 2021 law at 0.0%.
- **The pages.** Three show another gap in their check: the 2017 child credit, the AMT relief and the repeal of the corporate minimum tax. The error range on the page for a 39.6% top rate, and on a rise in income tax rates in Tailor, narrows from 14.6% to 13.0%.
- **The accuracy limits.** The one for spending laws gets tighter, from 10% to 6%. None was loosened.
- **What guards it.** A test fails on a row whose published figure has no years on record and on a row that runs on others. A second test works out again every amount that the reasons for these gaps quote.
- **One is left.** The $50 carbon tax still runs on other years than its figure. Its amount has to come from emissions first, which is next on the roadmap.

## 2026-12-28 — The household file, made anew by CBO's rules

Plan and outcome: [`planning/lanes/REVIEW_household_file.md`](../planning/lanes/REVIEW_household_file.md). 10 proposal pages and 11 comparisons move, and the "Who pays" tables of 22 pages. ERR-2026-037 and ERR-2026-038 are the correction notices.

- **What it is.** The scores of household credits and most "Who pays" tables add up families from the Census Bureau's survey of March 2024. The file that holds them had five faults. Its returns were put together by a rule of this project, most kinds of income were missing, the copy that was matched to IRS totals had lost most families that file no return, every return had the deductions of people who itemize, and nobody was a head of household.
- **Who files with whom.** The file now follows the programs that CBO publishes for the same survey, and it finds as many people of each kind as CBO does at each of CBO's four stages. It has every kind of income the survey asks about. The returns that are filed match the IRS's returns and income for 2023 in every class above $15,000. Another 26.3 million families file nothing and stay in.
- **Deductions** go to the returns that itemize: 15.3 million above $15,000 of income, where the IRS counts 14.9 million. There were 77.7 million.
- **"Who pays" beside published tables.** The average gap for ending the SALT cap goes from 6.9 to 3.6 share points, for the 2017 law's rates from 0.9 to 0.2, for its child credit from 1.7 to 1.5, and for the 2021 payments and credits from 3.3 to 2.8. Returns above $1 million get 41% of the tax cut from ending a $10,000 cap here, where it was 29%. The Joint Committee has 52%.
- **The pages.** The 2021 child credit goes from $675.1B to $649.6B, and the archived extension of the 2017 child credit from $757.2B to $700.6B. The other eight move by less than 3%: the American Family Act to $1,467.6B ($1,472.5B), the Keep Your Pay Act to $5,837.4B ($5,869.5B), the Working Americans' tax cut to $1,409.8B ($1,418.3B), the credit for workers without children to $131.0B ($132.5B), and the deductions for people 65 and older to $220.0B ($215.9B), for overtime to $97.9B ($96.0B), for tips to $45.2B ($44.0B) and for car loans to $15.2B ($15.0B).
- **The comparisons.** All 11 are real-policy checks. Seven came closer to their published figure and four moved away, and the average stays at 27.1%. The largest step away is the Treasury's 2024 design of the credit for workers without children, from 1.1% to 11.8% under. Full-time students under 24 do not get that credit here any more. The old file did not say who studies.
- **A reason that was half of the story.** The page on the American Family Act said that too little of today's credit in the survey made most of its gap to the Tax Policy Center. The new file has 99% of the credit that CBO projects, and the gap is 8.6%, where it was 9.0%. The old file also had too many children in families with high incomes, and the two errors nearly canceled. The page says so now.
- **Build.** The three overlaps that are measured on the file get smaller. The one between ending the SALT cap and a 39.6% top rate goes from 16.3% to 10.4% of what the rate raises. One who-pays label changes, for the Keep Your Pay Act. No starting package does.
- **A second look.** The household calculation has a total of its own for a year. For a 39.6% top rate it was 31% under the page's score and is 1% under now, and for a 45% rate it was 40% under and is 1% under. I had not announced this check in the plan.
- **What is still wrong.** The survey has about 61% of the pensions and 34% of the business income that CBO counts, and wages stand in for both. Today's earned income credit is 18% too small in the file. The roadmap has what comes next.

## 2026-12-27 — When income-tax money arrives, who responds to a rate change, and the minimum tax

Plan and outcome: [`planning/lanes/REVIEW_income_tax_timing.md`](../planning/lanes/REVIEW_income_tax_timing.md). 21 proposal pages and 39 comparisons move. ERR-2026-035 is the correction notice.

- **When the money arrives.** A score counted a whole year's income tax in the fiscal year of the same number. A fiscal year ends in September, and part of the tax is paid with next spring's return, so the ten years held money that comes after them. The calculator still works out tax years. A last step now puts 70% of a change in the rates into the same fiscal year, 60% of a change in itemized deductions, 47% of the child credit, 45% of the tax on capital gains, 30% of the minimum tax, 10% of a credit that is mostly refunded, and nothing of the tax on gains at death. The shares come from the Joint Committee on Taxation's yearly table for the 2017 law and a CBO letter of 2006.
- **Who responds.** Everybody responded to a rate change as strongly as people in the top tax bracket, with an elasticity of 0.25. That stays for the top bracket. Everybody else now has 0.03, the middle of what the Joint Committee measured where the old 15% bracket ended (JCX-2-17). For the brackets from 24% to 35% that is an assumption, and the pages say so.
- **The minimum tax.** A cut in the ordinary rates leaves more people on the alternative minimum tax (AMT), which takes back part of it. Each return's minimum tax is now worked out again. It takes back $1.0 trillion of a five-point cut and $25B of a two-point cut above $50,000, and nothing from a rise in the rates under today's law. Under the law before 2018 it takes 13% of one more point on every rate.
- **Sales made a year early.** People sell before a tax on gains goes up. The score took those sales out of the first year and never counted the tax on them in the year before. It does now. I added this to the plan after I had seen the first results, and the plan says so.
- **The pages.** The five-point cut of every rate goes from $6,876.7B to $5,992.5B, and the two-point cut above $50,000 from $1,401.6B to $1,491.3B. The 39.6% top rate brings in $432.8B (was $418.1B), the Millionaires Surtax Act $779.0B ($749.7B), and taxing gains at death $320.1B ($368.0B). Repeal of the SALT cap costs $1,109.5B ($1,175.4B) and the Keep Your Pay Act $5,869.5B ($6,118.3B).
- **The comparisons.** 19 came closer to their published figure, 18 moved away and two have the same gap. The option checks go from 12.7% to 12.5% on average, with 39 of 45 within 25%, where it was 40. The real-policy checks go from 26.8% to 27.1%, and the tuned ones from 8.2% to 8.3%. Surtaxes come much closer (18.2% to 11.6%) and ordinary rates move away (12.6% to 14.6%). For those, two old errors had hidden the calculator's low income under every rate, which is on the roadmap.
- **The accuracy limits.** The owner lowered one, from 40 to 38 option checks within 25%. One got tighter, from 23% to 15% for income surtaxes.
- **Comparisons on their document's years.** CBO, the Joint Committee, the Treasury and Penn Wharton count fiscal years. Tax Foundation counts calendar years, so its figures and the blind tests are set beside whole tax years, as before. The cross-check with two open-source tax models sets the calculator beside each of them on that model's own years.
- **One amount left out at a time.** The average goes from 28.6% to 28.0%. The held-out child credit of 2021 is now timed like its row, which took that one from 10.0% to 14.7%.
- **On the pages.** Methods has a new section on when the money arrives, the Glossary has an entry on fiscal years and tax years, and "Show the working" names the money that comes after the ten years, what the minimum tax takes back, and the early sales. The "Who pays" tables count a whole tax year.
- **Notes on gaps.** Three went out because their gap is now under 15%. Four were corrected, and three new ones wait for the owner.
- **The blind tests' reasons.** Accuracy said that Tax Foundation uses a lower elasticity for capital gains than the calculator, which its own description of its model contradicts (ERR-2026-036). It also named a difference in years that is not there. Both are corrected, in the text and in the three notes.
- **Slower.** The first answer to a change of rates in Tailor takes about a second longer, because the checks behind its error range work out the minimum tax too.

## 2026-12-27 — A pass over the site's design, on a computer and on a phone

No score, comparison or average moves. I opened every page on a computer and on a phone, in light and dark, and wrote down about 85 things that were hard to read, to find or to use. The work is in ten pull requests: #429, #432, #435, #438, #441, #444, #446, #447, #449 and the one with this entry.

- **Proposal pages.** What a reader can do with a figure, the links to the page's sections, and a warning not to quote it now stand right under the figures. They used to come after the check, the table of differences and the math.
- **Explore and Build.** The calculator's figure and the published one stand in columns, with bars on one scale. Build has a search box, and its panel lists the package and takes a policy out. On a phone the panel covers about a quarter of the screen at most, where it covered three quarters.
- **Tables.** On a phone about 45 tables hid their last columns. Now every figure is on the screen, or the name of its row stays in view while the table slides.
- **Charts.** No word in a chart is smaller than 11 pixels, at any width, and none is cut off by the edge of its drawing. On a tablet, Budget's words were 7 pixels tall.
- **Long pages.** The header and the title have one place on every page. Audit, Methods, the Glossary and What changed list their sections. What changed is half as long and Methods a third.
- **Ask, Generations and Social Security.** On a phone the thing to use comes first, and its result is on the screen. A result on Generations says which rates it was run on, and says so when a slider has moved since.
- **Classroom.** A question shows its paragraphs, lists and formulas. Seven lists had run into the text. The blank worksheet prints each question's settings and has room for the answer. An empty Compare page offers four sets of proposals to start from.
- **Keyboard and screen reader.** A table that slides can be slid with the arrow keys. Nothing the Tab key reaches is hidden behind a part that stays on the screen. A button that switches itself off or goes away leaves the keyboard where it was. In Ask, pressing Enter twice stopped the question and deleted it. Now the second press does nothing, and a question that is stopped goes back into its box.
- **A page that fails** says so under the site's menu, with a button to try again and an address to write to. It used to be a bare message without a menu.
- **What guards it.** The layout check (`web/scripts/layout-check.mjs`) opens about 40 pages at up to four widths, more than 90 views in all, and fails on about 60 kinds of fault, where it knew about 30. The new ones cover, among other things, the size of a finger's target, cut-off tables and labels, links that lead nowhere, and the keyboard's path through every page.

## 2026-12-27 — A 4% tax on stock buybacks

Plan and outcome: [`planning/lanes/REVIEW_congress_buyback_tax.md`](../planning/lanes/REVIEW_congress_buyback_tax.md). The last of six pages on proposals the new Congress may debate. No older score moves.

- **The proposal.** A company listed on a stock exchange pays 1% of what it spends on buying back its own shares. S. 4796, the Stock Buyback Accountability Act, would raise that to 4%. The page starts the higher rate on January 1, 2027.
- **The page** has $144.7B of revenue over FY2026–2035. Companies pay the tax with a return in the following year, so the first full year is 2028, with $16.5B.
- **The published figures are a factor of three apart.** For the same rate in the President's 2025 budget, over FY2025–2034, the Joint Committee on Taxation and Tax Foundation have $79B, Penn Wharton $129B and the Treasury $166B. The calculator gives $170.3B on those terms. In January 2025 Penn Wharton had $246.4B for FY2026–2035. I wrote the page's score down before I opened any of them, and the method did not change afterwards.
- **The check.** The new comparison `jct2024_buyback_tax_4pct` is with the Joint Committee's figure, which I found only in a paper of the Committee for a Responsible Federal Budget. The calculator is 115.6% over it. No comparison that counts has a larger gap.
- **What none of them says** is how far companies would cut their buybacks. One study finds 5% to 10% for today's 1%. The calculator takes 7.5% for each point, which makes 21% at 4%. It would take 54% to give the Joint Committee's figure, unless that committee starts from fewer buybacks.
- **The method** is the new `fiscal_model/buyback_tax.py`. It starts from CBO's projection of what today's tax brings in. It counts fewer buybacks, lower income and payroll taxes, and more tax on dividends. "Show the working" gives the three amounts, and the Parameters page the four numbers behind them.
- **With economic feedback** the page has $163.3B, because less debt costs less interest.
- **The averages.** This one row takes the real-policy checks from 25.4% over 61 to 26.8% over 62. No option check moves.
- **Build** lists the proposal at the Joint Committee's $79B, like every other one with a published figure.
- **Published estimates.** The five figures are in the ledger and wait for the owner's check, so the site's table of outside estimates does not have them yet. The page names them in its limits.

## 2026-12-27 — An end to 100% bonus depreciation

Plan and outcome: [`planning/lanes/REVIEW_congress_bonus_depreciation.md`](../planning/lanes/REVIEW_congress_bonus_depreciation.md). The fifth of six pages on proposals the new Congress may debate. No older score moves.

- **The proposal.** Since January 2025 a business may deduct the whole price of new equipment and software in the year it starts to use them, and the July 2025 law made that permanent. The page ends it for what is put into use after December 31, 2026. I found no bill with these terms. Rep. Neal, who will chair the Ways and Means Committee, has said that the full write-off should be rescinded.
- **The page** has $538.4B of revenue over FY2026–2035, $113.7B of it in 2027 and $28.1B in 2035. The deductions are not lost. They move to later years, so the revenue is largest at first.
- **The check.** I found no published score of an end to the write-off, and the page says so. The same calculation puts the write-off in the 2025 law at $487.3B over FY2025–2034. The Joint Committee on Taxation has $362.7B, so the calculator is 34.4% over, and the Budget Lab at Yale had $456B for a similar change. The new comparison `pl119_21_full_expensing` is with the Joint Committee's score.
- **What I can't explain.** The value of a deduction comes from the Joint Committee's yearly lists of tax breaks. Those rise by $292.4B over 2026 to 2028 from the old law to the new one, while its estimate of the write-off for the same years is $187.8B. No factor brings the calculator's result to that score.
- **The method** is the new `fiscal_model/bonus_depreciation.py`. It takes what businesses buy by type of asset, and the tax rules for each type, from two models that CBO publishes. The share they claim comes from tax returns. The data are in `fiscal_model/data_files/business_investment/`.
- **With economic feedback** the page has $541.9B. The stock of equipment shrinks when it costs more to use, which takes $79.4B of revenue away. The view had such a channel only for the corporate rate, and it covers the write-off now. The corporate pages are the same to the last digit.
- **"Who pays".** No table is shown, because I found no published split that covers corporations and other businesses together.
- **The averages.** The real-policy checks go from 25.2% over 60 to 25.4% over 61. No option check moves.
- **Build** lists proposals with a published score, so this one is not in it.
- **Methods.** The Methods page has a section on the write-off of equipment.

## 2026-12-27 — The Keep Your Pay Act, part by part

Plan and outcome: [`planning/lanes/REVIEW_congress_keep_your_pay.md`](../planning/lanes/REVIEW_congress_keep_your_pay.md). The fourth of six pages on proposals the new Congress may debate. No older score moves.

- **The bill** (S. 4042) raises the standard deduction to $37,500 for one person and $75,000 for a couple, replaces today's child credit with a monthly one, pays workers without children up to $1,502 in place of $664, and raises the two highest tax rates to 41% and 43%.
- **The page** has a cost of $6,118.3B over FY2026–2035: $5,707.9B for the deduction, $1,381.9B for the child credit and $86.6B for workers without children, less $1,058.1B from the higher rates. Tax Foundation has $6,712.5B, the Budget Lab at Yale about $5.4 trillion and Penn Wharton $4,985.0B. The calculator's answer was committed before any of the three was opened, and it has not changed since.
- **Part by part.** Tax Foundation and Penn Wharton print an amount for each part, so the page sets the calculator's own beside them (`fiscal_model/data_files/validation/bill_parts.csv`). A total this large can hide errors that cancel. The largest gap is the child credit, where Tax Foundation has $1,795.4B.
- **Timing.** Penn Wharton counts most of a year's tax cut in the next fiscal year, when refunds are paid. On its timing the calculator's three tax cuts come to $6,461.1B, beside its $6,430.8B. When income-tax money arrives is the first item on the [roadmap](../planning/ROADMAP.md).
- **The method** is in the new `fiscal_model/standard_deduction.py`, on the returns that price the SALT cap, and `fiscal_model/keep_your_pay.py` adds up the parts. Two results fell outside what the plan had allowed. The higher rates raise more than expected, because the range had not been raised to the incomes of these years. And the same code comes out 19.0% under the Joint Committee on Taxation's cost of the 2025 law's own larger deduction, where 15% was allowed. The plan has the two reasons.
- **The page on the Working Americans' Tax Cut Act** names a limit that this plan brought up. The score lets credits such as those for education and child care shrink with the tax. If nobody lost any, its tax cut would cost 11.6% more.
- **"Who pays"** comes from the survey's families, scaled in each income class to the amount on tax returns. The first fifth to the last get 5%, 6%, 16%, 37% and 35% of the net tax cut of 2026. Families with $1 million or more pay $156,000 more on average.
- **The averages.** The real-policy checks go from 25.5% over 59 to 25.2% over 60. No option check moves.
- **Build** treats the bill as another version of what it contains. A package can hold it, or another child credit, another top rate, a surtax on high incomes or the tax cut of the Working Americans' Tax Cut Act. It already includes the larger credit for workers without children. No starting package changes.
- **Methods.** The Methods page has a section on a larger standard deduction.

## 2026-12-27 — The American Family Act's monthly child credit, and CBO's number of children

Plan and outcome: [`planning/lanes/REVIEW_congress_child_credit.md`](../planning/lanes/REVIEW_congress_child_credit.md). Correction `ERR-2026-034`. The third of six pages on proposals the new Congress may debate.

- **The bill** (H.R. 2763 and S. 1393) ends today's child credit and pays one every month: $300 for a child aged 6 to 17, $360 under 6 and $2,400 for the month of birth, rising with prices. All of it is paid out, whatever the parents earn. It shrinks to $2,000 a year for each child at higher incomes and then to nothing.
- **The page** has a cost of $1,474.8B over FY2026–2035. The Tax Policy Center has $1,353.5B, so the calculator is 9.0% over. Most of the gap is the credit that the bill replaces: the survey has $1,260.6B of it over the ten years, and CBO projects $1,345.2B. With CBO's amount the calculator would be 2.7% over. The center's figure was opened after the calculator's answer was committed, and the method was not changed afterwards.
- **What was wrong on the older page.** The page on the 2021 child credit counted the 69.0 million children of the survey in every year. CBO expects 71.5 million in 2026 and 65.7 million in 2035. Both pages now follow CBO's population projection, in the new `fiscal_model/cbo_population.py`. The 2021 credit goes from +$700.4B to +$705.0B, with more in the first years and less in the last ones, and its comparison with Tax Foundation from 5.0% over to 4.2%.
- **Who gets less.** The bill does not let families keep today's credit where it is larger. About 2.9 million families would get less in 2026, by $279 on average, most of them with incomes between $200,000 and $500,000. The page says so.
- **"Who pays"** comes from the same families. Its fifths differ from the center's, and the page explains why: the center counts more kinds of income, allows for the size of the family and puts equal numbers of people in each fifth.
- **The averages.** The real-policy checks go from 25.8% over 58 to 25.5% over 59. No option check moves.
- **Build** treats the act and the 2021 credit as two versions of one proposal, so a package can hold only one. No starting package changes.
- **Methods.** The Methods page has a section on a child credit paid every month.

## 2026-12-27 — The Working Americans' Tax Cut Act, one page for each half

Plan and outcome: [`planning/lanes/REVIEW_congress_exemption.md`](../planning/lanes/REVIEW_congress_exemption.md). The second of six pages on proposals the new Congress may debate. No older score moves.

- **The bill** (S. 4083 and H.R. 7937) takes the income tax off the first $46,000 of income, or $92,000 for a couple who file together, and helps people up to 1.75 times that amount. A surtax pays for it: 5% of income above $1 million, 10% above $2 million and 12% above $5 million, with higher lines for couples.
- **The tax cut** costs $1,469.6B over FY2026–2035. In 2026 it lowers the tax of 66.8 million returns. That is 6.0% under Tax Foundation's $1,563.0B and 7.5% over Penn Wharton's $1,366.5B.
- **The surtax** raises $771.1B. Tax Foundation has $1,476.7B and Penn Wharton $1,630.4B. The gap is the response of gains and dividends, as on the page of the Millionaires Surtax Act. With the response in the Budget Lab at Yale's public code, and none of other income, the calculator gives $1,487B.
- **Why two pages.** The bill as a whole is the small difference between two large amounts: +$698.5B by these scores, +$86.4B by Tax Foundation's and −$263.9B by Penn Wharton's. One gap for the whole would hide that the calculator is close on one half and far off on the other. Each page gives the total and links to Build with both halves chosen.
- **Two scores of the tax cut.** The first, $1,505.7B, was committed before anybody else's was opened. Writing up the method showed that it left out three parts of today's law: credits that are paid out when no tax is left, the deductions for tips, overtime and car loans, and the one for gifts of people who do not itemize. The correction was planned in writing before it was made. It takes the score further from Tax Foundation's, from 3.7% under it to 6.0%, and the page uses it.
- **The method** is in the new `fiscal_model/tax_exemption.py`, on the returns that price the SALT cap. `fiscal_model/additional_deductions.py` gives each return the deductions that the 2025 law put beside the standard one. Today's tax before credits comes within 0.7% of CBO's projection in every year.
- **"Who pays"** has both halves, from the household file. For the limit, all of today's law is moved to the incomes of the file, because it matters how close a family is to each amount.
- **The averages.** The real-policy checks go from 25.7% over 56 to 25.8% over 58. No option check moves.
- **Build** adds the two halves up, because nobody is in reach of both. It says that it has no joint estimate for the limit together with another cut in the income tax. No starting package picks either half.
- **Methods.** The Methods page has a section on limits on what people owe.
- **The time it takes.** The tax cut lays out each year's returns once. Working out all 127 comparisons in a new process takes 19 seconds on my machine, where it took 42 before that and before the change below.

## 2026-12-27 — The tables that come with the calculator are read once

Every score made its own loader of the IRS tables, and every loader read them again.

- **A faster start.** Working out all comparisons in a new process takes 12 seconds on my machine,
  where it took 31. The older app does that before it shows its first proposal, and on a busy
  machine its browser check went past its limit of 25 seconds.
- **What changed.** The IRS and capital gains tables are read once (`fiscal_model/data/`), and the
  tariff model remembers which goods each tariff covers.
- **No number moved.** All fields of the 125 comparisons are the same to the last digit.

## 2026-12-27 — The engine works out only the comparisons an answer shows

An answer from the scoring engine says how far the option checks of the same kind were off, and it carries the policy's own comparison where there is one. For those two the engine worked out all 125 comparisons.

- **What it cost.** The live engine starts a fresh process after every quiet spell, and the first visitor to score a change in Tailor waited for every comparison. On a machine with four cores that answer took 12.5 seconds, and each new proposal with a long calculation added to it.
- **What changed.** `rows_in` in `fiscal_model/validation/scorecard.py` works out one category of comparisons and keeps it. An answer asks for the option checks and for the policy's own category. The API's scorecard and the checks on GitHub still ask for all of them.
- **The older app's Methodology page** waited for every comparison too, although the section that shows them starts closed. It now reads the comparisons of the last export, as the website's Audit page does, and draws in half a second instead of 11.2 seconds.
- **What it saves.** The same first answer now takes 1.2 seconds, and the older app opens its first scored page in 3.6 seconds instead of 17.6. A proposal that joins the comparisons no longer slows down the answers about other policies.
- **No number moved.** All 4,625 fields of the 125 comparisons are the same to the last digit, and so is the export.

## 2026-12-27 — The Millionaires Surtax Act, and gains inside a surtax

Plan and outcome: [`planning/lanes/REVIEW_congress_surtax.md`](../planning/lanes/REVIEW_congress_surtax.md). Correction `ERR-2026-033`. The first of six pages on proposals the new Congress may debate.

- **What was wrong.** A surtax falls on all income, gains included, and people sell less when a sale is taxed more. The capital gains pages have always counted that. The three surtax pages gave gains the weak response of wages, so they showed about twice what the calculator's own method supports. In the four checks against CBO's options the threshold also rose with incomes, where CBO's rises with prices or follows the standard deduction.
- **The method** is in the new `fiscal_model/surtax.py`. Gains and dividends of the people above the threshold respond as on the capital gains pages, and other income responds as before. A surtax can have several steps and a later first year. Its threshold stays fixed, rises with prices, or follows the standard deduction and a tax bracket, whichever its source says, and it is compared with income per return.
- **The three pages** over FY2026–2035: 5 points above $1 million −$820.4B → −$394.1B, 3 points above $2 million −$435.8B → −$231.3B, 2 points on high earners −$505.6B → −$323.4B.
- **The new page** is the Millionaires Surtax Act (S. 4306 and H.R. 8294): 10% of income above $1 million, or $2 million for a couple who file together, from 2027. It raises $749.7B over FY2026–2035. In 2027 about 0.3% of returns would pay it.
- **The Budget Lab at Yale has twice as much**, $1.5 trillion, for a surtax that differs only in its first year and in thresholds that rise with prices. On that design the calculator gives −$781.6B. With the response in the Budget Lab's [public code](https://github.com/Budget-Lab-Yale/Tax-Simulator/blob/main/src/behavior/kg/62.R) in place of its own, it gives −$1,450B. So the gap is how far people respond, and the page says so.
- **A check at the top of the scale.** The surcharge that the House passed in 2021 starts at $10 million, and until now no surtax in the checks started above $218,450. It was registered before the calculator scored it. The result is 44.6% under the Joint Committee on Taxation's figure, where the old method is 68.7% over.
- **The averages get worse.** The four older checks on surtaxes go from 6.5% to 11.7% off, because their two faults had hidden each other. With the 2021 surcharge the five average 18.2%. All option checks go from 11.5% over 44 to 12.7% over 45, and the real-policy checks, which the Budget Lab's surtax joins at 47.9%, from 25.3% over 55 to 25.7% over 56.
- **One accuracy limit goes up.** The average gap allowed on option checks for surtaxes goes from 7% to 23%, a quarter above the 18.2%, by the owner's decision of December 27, 2026. No other limit moves.
- **What this points to.** All five checks now come out under their figure, and the four older ones reach far down the income scale. The response of wages there looks too strong. It has to be fixed together with the year in which income-tax money arrives, because those two faults hide each other as well. That is the first item on the [roadmap](../planning/ROADMAP.md).
- **Build.** The new page enters a package at its published figure, and three starting packages pick it: Deficit Hawk −$9,047.2B → −$10,301.3B, Egalitarian −$5,734.6B → −$6,354.5B, Generational Steward −$9,111.8B → −$10,463.0B. To make room, the 39.6% top rate leaves the first two, the two proposals on foreign income leave Egalitarian, and the one on state and local workers leaves Generational Steward.
- **Two gaps where there are two.** Where a comparison covers the same years as the page but a slightly different design, the page now gives both gaps in one sentence. That also changes the wording on three tariff pages. Two figures over the same ten years are no longer said to cover different ones.
- **Methods, API and data.** The Methods page has a section on surtaxes. In `site_data/views/<id>.json` the working of a surtax has the behavior kind `surtax`, with `lost_on_gains` and `lost_on_other_income`.

## 2026-12-27 — The calculator beside two open-source tax models

Plan and outcome: [`planning/lanes/REVIEW_crs_cross_check.md`](../planning/lanes/REVIEW_crs_cross_check.md). No score, comparison, average or limit moves.

- **What it is.** The Congressional Research Service ran eleven options through the Yale Budget Lab's Tax-Simulator and the Policy Simulation Library's Tax-Calculator ([R49052](https://www.everycrsreport.com/reports/R49052.html), July 2026). The Audit page and `docs/VALIDATION.md` now set the calculator beside both on the five it can express, and say why it leaves out the other six. It is a comparison between models. It is no kind of check, enters no average, and no input is set from it.
- **How it was done.** The method, a range for every gap and the calculator's own answers were committed before the report's table was opened. The results for the 39.6% top rate had been read earlier, and the page says so.
- **What came out.** Before responses, the calculator is within 7% of both models on the 39.6% top rate, on 2 points off every ordinary rate and on a $10,000 SALT cap. Without the Social Security cap it is 2.8% above Tax-Calculator before the offset and 15.8% below Tax-Simulator after it.
- **Both misses are on a lower capital gains rate**, where the two models are 80% apart from each other. The calculator's response takes back 79% of the cost, which leaves $45.0B against Tax-Simulator's $220.2B. Six of the eight new gaps are inside the ranges written down before.

## 2026-12-27 — Shorter, clearer and more consistent wording on the site

No score, comparison or average moves, and no caveat is lost. The work is in five pull requests: #431, #433, #436, #437 and the one with this entry.

- **One name for one thing.** On a proposal's page the money that comes back through the economy had four names. It is now "revenue feedback", and the view that counts it is "with economic feedback". An entry on Explore is a "proposal", where some pages said "preset", and scores cover "years", where many sentences said "window". The list is in [`STYLE_SHEET.md`](STYLE_SHEET.md).
- **Less repetition.** Audit gave the real-policy averages twice, Build said three times which total leads, and the "How to read this page" boxes on three model pages repeated the introduction above them. Those boxes now explain the figures.
- **Sentences that were wrong.** Tailor said its capital gains elasticity measures the timing of sales, and it sets the lasting response. Methods gave the revenue lost in its example of the 28% corporate rate without the interest saved, so the figures did not add up. Audit said that blind tests are never averaged, below a card with their average. Several notes said "left" and "right", which is wrong on a phone.
- **What did not change.** The notes on gaps, the glossary, the parameters and the names of the proposals come from the exported data and read as before.

## 2026-12-27 — A short instruction file, one roadmap, and accuracy figures that a script writes

No score, comparison or average moves.

- **`CLAUDE.md` is 18 KB, down from 247 KB.** It holds the rules, the commands and a map of the files. The record of finished work that had filled it is kept word for word in [`planning/HISTORY.md`](../planning/HISTORY.md), with the README's sections on model maturity and validation. The README is 49 KB, down from 95 KB.
- **`scripts/build_current_evidence.py` writes the accuracy figures** into the README, `CLAUDE.md` and the opening of `docs/VALIDATION.md`, and a test compares the three with the report. The opening of the validation document had still said that 110 of 118 comparisons use a published figure. It is 115 of 123.
- **[`planning/ROADMAP.md`](../planning/ROADMAP.md) is the one list of what comes next.** The twelve older plans say under their titles that they are records.
- **The export keeps ten digits of a number.** The last digits of a float differ between machines, so the nightly job had been committing up to 26 files in which nothing had changed. No number in the export changes by more than one part in two billion.
- **The nightly job stops repeating one warning.** A row of the Bill tracker's list can now say on which day somebody checked a CBO document that congress.gov does not link to the bill. H.R. 1968 has one, which was chosen on purpose.

## 2026-12-27 — The tariff pages start from the tariffs in force, with the method CBO published

Plan and outturn: [`planning/lanes/REVIEW_tariffs_in_force.md`](../planning/lanes/REVIEW_tariffs_in_force.md). Correction `ERR-2026-031`.

- **What was wrong.** No page said what today's tariffs raise. Two of the five tariff pages priced campaign proposals, one a set of tariffs the Supreme Court struck down, and two the first announcement of tariffs that agreements and later proclamations have changed. All five used one response for every good and country, on imports that stayed at their 2024 level.
- **The method** is the one CBO published for its own conventional tariff estimates, rewritten in `fiscal_model/tariff_model.py`. It works over 11,289 kinds of goods and 221 countries. Buyers switch between countries, between goods and to American goods, a little at first and fully by the tenth year. Imports grow as CBO projected in January 2025, and part of each tariff is lost in income and payroll taxes, by the Joint Committee's share for that year.
- **Two checks came before any page.** With the tariffs CBO scored in November 2025, the method returns CBO's revenue exactly, $2,380.6B over FY2026–2035. At today's rates it puts customs duties at $24.5B a month in 2026, against the $25.6B the Treasury collected in November.
- **Five new proposals start from the tariffs in force on December 27, 2026.** Over FY2026–2035, ending every tariff added since January 2025 costs $1,542.8B. Ending only the July 2026 tariffs on 60 economies costs $638.0B, only the metals tariffs $506.0B, and only the ones on cars, trucks and parts $340.3B. CBO's option of two more points on all imports raises $444.1B.
- **The five older proposals are archived** and scored the same way: the 10% tariff on all imports −$1,381.0B → −$2,382.0B, 60% on China −$333.8B → −$677.0B, the April 2025 tariffs by country −$1,655.3B → −$2,388.9B, 25% on cars and parts −$576.6B → −$416.9B, 25% on steel and aluminum −$214.9B → −$145.4B.
- **Ten comparisons with published estimates**, each on its document's years. Seven are within 15%. Ending every tariff added since January 2025 is 8.7% over Tax Foundation's total, which also counts tariffs the calculator leaves out. On the ones both count, the gap would be about 19%. Ending the metals tariffs is 67.4% over, mostly because buyers switch back further in CBO's method. The April 2025 tariffs went from 10.3% to 54.0% over. Thirteen of the fifteen results were inside the range written down before the first run, and the two that were not (China and the April 2025 tariffs) stay as they came out.
- **The car comparison has a new figure**, Tax Foundation's −$404.7B for the tariff as announced. The −$386.2B it had is for the tariff of 2026, after the agreements.
- **The average gap of the real-policy checks** goes from 28.7% over 50 to 25.3% over 55. On the same 50 rows it is 26.0%. The count of comparisons with a published figure goes from 110 of 118 to 115 of 123. The option checks do not move.
- **Left out, and named on the pages:** the tariffs on patented drugs, certain chips, polysilicon, drones and quartz, for which I found no public list of goods good enough to price, and the end of the duty-free rule for small parcels.
- **A comparison with a slightly different policy says so.** Three pages set the calculator beside a score that does not cover quite the same policy: ending every tariff, the $3.5 million estate tax exemption and the insulin cap. The two older ones said the calculator had been run on the published estimate's terms, or answered the same question. All three now say that the two do not cover exactly the same policy, wherever the gap is shown, and why. The Audit table says it for those rows and for Treasury's 28% corporate rate. Correction `ERR-2026-032`. In the site's data the field is `own_row_scope_differs` on a proposal and `scope_differs` on a comparison.
- **The Audit page's table of real-policy checks fits a computer screen.** Two long remarks in its Window column had pushed the gap off the right edge.
- **An assumption to know about.** The July 2026 tariffs skip goods that pay a metals or vehicle tariff. The pages assume they would still skip them once that tariff ends. If they did not, ending the metals tariffs would cost $377.7B and ending the vehicle tariffs $197.7B.
- **Each live tariff page shows where its score comes from:** how much of it each tariff accounts for, where the proposal covers more than one, and how much the goods from each country do. The numbers are in `site_data/views/<id>.json` under `tariffs`. The page's working also gives the two things that shrink what a tariff brings in, in dollars: buyers who switch away from the taxed goods, and lower income and payroll taxes.
- **Each live tariff page names the tariffs it starts from,** wherever the score is shown, because CBO's February 2026 projection counts tariffs that have ended since and lacks the newer ones. In the site's data the field is `starts_from`. An older proposal whose tariff is in force today is no longer described as part of the July 2025 tax law, and the 25% car tariff no longer shows $0 against today's law, because some countries pay a lower rate.
- **API.** `POST /score/tariff` scores a tariff on top of the ones in force. `target_country` now limits it to one country (it had been accepted and ignored), a name the tables lack is refused, and `import_base_billions` may be left out.
- **Data.** The tables in `data_files/trade/tariff_*.csv` are built by `scripts/build_tariff_tables.py` from pinned commits of CBO's tariff model and the Yale Budget Lab's tariff tracker. `tariffs_in_force.csv` lists the tariffs added since January 2025, each with its source.

## 2026-12-27 — One switch says which CBO projection the site runs on

Plan and outturn: [`planning/lanes/REVIEW_new_cbo_edition.md`](../planning/lanes/REVIEW_new_cbo_edition.md). No score, comparison, average or amount moves.

- **Why now.** CBO plans to publish its projections for 2027 to 2037 [early in 2027](https://www.cbo.gov/publication/62934). On that day every live page has to change its tables, the name of the projection and its ten years together. Thirteen files named the projection. Missing one mixes two projections without an error, which is what the corporate pages did until December 23 (`ERR-2026-015`).
- **The switch** is `LIVE_EDITION` in the new `fiscal_model/edition.py`. Every module that reads one of CBO's tables asks it, and so do the first year of the pages and the sentences that name the projection.
- **Comparisons with published estimates stay where they are.** In a first trial 17 of the 118 moved along with the pages. A comparison now runs on the February 2026 projection, or on an older one that it names, and records which. Four live pages name the older projection their comparison ran on.
- **Remembered answers belong to a projection.** The premium figures behind the employer health limit, and the scorers that Compare and Build keep for reuse, were stored without saying which projection they came from. With one projection in use nothing went wrong.
- **A rehearsal:** `python scripts/rehearse_new_edition.py` makes up a projection for a year later, switches a copy of the repository to it and prints what moves. 51 of the 61 proposals do and no comparison does. Reading the site built on that projection turned up twelve sentences with a typed year, such as "This page starts the tax in 2026". They now take the year from the switch, and the rehearsal lists every sentence on a proposal's page that gives only the first or last of the old ten years.
- **Tests that hold a figure worked out on February 2026 name that projection**, so they go on passing. What fails after a switch is the list of texts and figures to bring up to date.
- **A line that CBO renames or drops** now fails a test. CBO's tables lost ten lines between January 2025 and February 2026, none of them in use on the newer edition. The budget table counts an absent line as zero, so a renamed Medicaid line would have shown no Medicaid, while the total still matched CBO's.
- **The steps for the day** are rewritten and a quarter as long: [`BASELINE_ROLLOVER.md`](BASELINE_ROLLOVER.md).
- **API and site data:** `scored_baseline` on every scorecard entry, and `own_row_scored_baseline` in a proposal's check, name the projection the comparison ran on.

## 2026-12-26 — The tracker's nightly job reads the listed bills, and a bill lapses with its Congress

Plan and outturn: [`planning/lanes/REVIEW_bill_tracker_nightly.md`](../planning/lanes/REVIEW_bill_tracker_nightly.md). No score, comparison, average or amount moves.

- **What was wrong.** The job asked congress.gov for the bills changed since its last run, read at most 250 of them and then moved its marker to the present. It never asked again for the ones it had not read, and its database held 13,172 of at least 21,022 measures. On December 26 congress.gov did not answer, and the job moved the marker all the same. The number of the 119th Congress, which ends on January 3, 2027, was typed into the job and onto the page.
- **What it does now.** Each night it asks congress.gov for each listed bill and writes `bill_tracker/bill_status.json`: the title, the last step with its date, the CBO estimates congress.gov links to the bill, and the day of the reading. A bill it could not read keeps its older entry, and the page gives that entry's date. The export and the commit run either way. The job fails once a listed bill has gone more than three days unread.
- **A bill lapses when its Congress ends**, unless it is law by then or both chambers have passed it and the President still signs it. Its row then says how far it came. A veto has its own status.
- **A newer CBO estimate** that congress.gov links to a listed bill shows on the bill's row and in the job's log. The amount changes only when somebody has read CBO's document.
- **Two more bills are listed**, 21 in all. S. 3385 adds $82.9 billion to deficits over 2026–2035 as introduced. H.R. 11321 adds nothing over 2027–2036 as the House passed it, because its revenue covers its spending. Both read "Not checked yet" until the first night.
- **The bill database is no longer updated.** The older Streamlit app still opens its copy, gives the copy's date and points to the website's page.
- **Ten proposal pages name a bill that lapses the same day.** Their notes now say which Congress the bill belongs to and its years, so they stay true after January 3.
- **What Congress finished in December changes no page.** The plan lists the six bills and what each one does to the taxes and programs scored here.

## 2026-12-26 — The Bill tracker lists only amounts read in CBO's own documents

Plan and outturn: [`planning/lanes/REVIEW_bill_tracker_amounts.md`](../planning/lanes/REVIEW_bill_tracker_amounts.md). Erratum `ERR-2026-030`. No proposal's score, comparison or average uses these amounts, and none moved.

- **What was wrong.** The page credited CBO with ten-year costs for 147 bills. cbo.gov refuses the nightly job, so every amount came from a file typed in by hand in April 2026. In 115 of the 147, the file's own entry carries another bill's name. I opened the CBO document behind each of the other 32, and 8 gave the amount shown. Fourteen were for spending that needs a later appropriation, nine documents were about something else, and one amount had the wrong sign.
- **What the page lists now.** 19 bills, in `bill_tracker/cbo_estimates_read.csv`. Each row has the version of the bill CBO estimated, the date, the years, the effect on spending, revenue and the deficit, any spending that needs a later appropriation, and a link to CBO's document. The reader refuses a row whose total is not spending less revenue, whose link is not CBO's or whose years are not a ten-year estimate's. A test compares each name with the bill's own title.
- **Notes on six bills.** Congress passed the Major Richard Star Act on December 16 inside a package of veterans' bills, whose June text also had versions of four other bills on the list. The farm bill became law on December 23 under another number, H.R. 11270.
- **Statuses** come from the last step's text and the chamber a bill began in. A House bill that the Senate had received could still read "Introduced" or "In committee". The page prints the date of the step.
- **The What changed page** no longer lists the "new CBO estimates" that came from the same file. It names a bill when one is added to the list.
- **What is gone:** the hand-made file, the module that looked for amounts on cbo.gov and matched them to bills by similar titles, three scripts that served them, and `tracker/scored.json`, which no page read. The table of amounts in `bills.db` goes the next time the database is opened. The older Streamlit app reads the same list.
- **Left for the next change** (made the same day, above): the nightly job reads at most 250 bills a night and then moves its marker, so about a third of this Congress's bills are missing, and it is written for the 119th Congress only.

## 2026-12-26 — The SALT scores work out who would itemize

Plan and outturn: [`planning/lanes/REVIEW_salt_method.md`](../planning/lanes/REVIEW_salt_method.md). Erratum `ERR-2026-029`. Two pages and four comparisons move, and no other score does.

- **What was wrong.** The score started from what people who itemized in 2023 paid in state and local taxes. It left out everybody who would start to itemize under a higher cap, kept the taxes of 2023 as those of the first year scored, ignored the alternative minimum tax, and added 5% for a response whose size no source gives.
- **What it does now.** From IRS tables for 2023, the calculator finds how much state and local taxes and other deductions vary among returns, by income and filing status. In each year, every return takes the larger of the standard deduction and its own list under that year's law, and its tax is worked out with the SALT deduction and without it. Incomes and returns move with CBO's projection. The module is `fiscal_model/salt_itemizers.py`.
- **The two pages, FY2026–2035.** Ending the cap goes from +$740.3B to **+$1,175.4B**. Keeping the raised cap after 2029 goes from +$119.3B to **+$286.6B**.
- **The comparison beside the live page gets worse.** For the years Tax Foundation counts, the calculator gives +$1,278.7B. It was 14.2% under [Tax Foundation's +$916.3B](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction-cap/) and is now **39.5% over** it. Two rules on gifts to charity explain a small part, and I found no reason for the rest. Published estimates of this cap are far apart: for what it raises over 2025–2034, [the Joint Committee on Taxation](https://www.jct.gov/publications/2025/jcx-35-25/) has $946B, [Tax Foundation](https://taxfoundation.org/wp-content/uploads/2025/09/FF865.pdf) $817B and the calculator $957B.
- **Three related comparisons get better.** The cap in the July 2025 law was 31.8% under the Joint Committee and is 1.2% over. Ending a permanent $10,000 cap was 31.0% under Penn Wharton and is 3.3% over. Ending the deduction was 33.5% under CBO and is 6.8% over.
- **The predictions.** The plan gave a range for each score before the first run. Both pages and the 2025 law's cap came out inside theirs, and the other three rows came out above. Nothing was changed after that run.
- **Two checks opened after the method was fixed.** One came out inside the range written down for it, and one didn't: today's deduction costs 7.2% less over fiscal 2031–2035 than the Treasury says, where the plan expected more. CBO also expects far more people to itemize after 2029. Both pages say so.
- **Averages.** The Real-policy checks go from 29.9% to **28.7% over 50** (median 26.8%, 15 within 15%), and the leave-one-out test from 31.5% to **28.6% over 19**. The option checks don't move.
- **Each comparison runs on its own document's law and years.** Penn Wharton's and CBO's rows had run on FY2026–2035 and now run on FY2025–2034, as their figures do.
- **The Methods page has a section on this deduction.** The worked comparison says that covering the same years makes the gap to Tax Foundation larger. The States page says that its table counts only people who itemized in 2022.
- **Gap notes on the Audit page.** The notes on three of the rows are gone, because their gaps are now under 15%. The one on the live page's row is written again and waits for approval.
- **Left as it was:** the States page's own method, and the "Who pays" split, which comes from a household file with too many itemizers.

## 2026-12-26 — In the economic view, less borrowing makes a loss of output smaller

Plan and outturn: [`planning/lanes/REVIEW_dynamic_borrowing_term.md`](../planning/lanes/REVIEW_dynamic_borrowing_term.md). Erratum `ERR-2026-028`. No conventional score, comparison or average moved. Figures are for FY2026–2035.

- **What was wrong.** The view with economic feedback has borrowing take 15% off the effect on demand for each $1 trillion of added deficits. For a proposal that lowers the deficit, the same formula made the loss of output larger, when less borrowing should make it smaller. The fault was found in September and had been on the list of open items since.
- **What it does now.** Added borrowing always lowers output and less borrowing always raises it. A proposal and its exact opposite give exactly opposite results. Borrowing can take away or give back at most the whole effect.
- **What moves.** The 38 proposals that lower the deficit. Ending the Social Security earnings cap loses $144.4B of revenue to lower output (it was $177.4B), and its total with feedback goes from −$2,257.7B to −$2,290.6B. The largest change in a total is 1.6%, for the $50 carbon tax. Of the 23 that raise the deficit only the five-point cut in every bracket moves, by $0.3B.
- **The 15% stays**, and it is still an assumption with no source. The direction is [CBO's](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), which expects private investment to rise by 33 cents for each dollar of deficit reduction.
- **The tariff module's own loss from slower output**, which the older app shows beside a tariff's score, uses the same engine. For the 10% universal tariff it goes from $223.5B to $178.1B, 12.9% of the score. Tax Foundation's own figure is 20.7%, so this one moves away from it. So does the 28% corporate rate, which now loses 25.6% of its score to feedback (it was 26.4%) against Tax Foundation's 28.6%.
- **Two wrong notes in the tariff module.** The universal tariff's comparison said that a tariff keeps 0.7125 of gross duty, and that has been 0.718 since September. A code comment still said that the score subtracts the cost of retaliation.
- **Left for a later change:** an effect of borrowing on private capital with a published size, together with an effect of taxes on work, checked against published dynamic scores.

## 2026-12-26 — The Generations page starts from an economy whose accounts add up

Plan and outturn: [`planning/lanes/REVIEW_generational_model.md`](../planning/lanes/REVIEW_generational_model.md). Erratum `ERR-2026-027`. No proposal's score, comparison or average uses this model, and none moved.

- **What was wrong.** The model started with a capital stock of 2.15 times GDP, a return of 11.3% and debt of 135% of GDP, where its own code asked for 3.0, 4% to 5% and 99%. About 9% of output had no use in its accounts. Nobody held the government's debt, so when interest rates fell, taxpayers gained and nobody lost.
- **Who was told the wrong direction.** For a change in the tax on capital, later generations: people born from 2014 on for a rate of 25%, and from 2011 on for 35%. For a change in Social Security benefits, people born from 1978 to about 1991. For a change in one rate, the direction for GDP, capital and wages was right.
- **What changed.** Households hold the capital stock and the debt, and they plan with the wage growth that the budget assumes. The discount factor is set so that the capital stock is three times GDP, which takes it from 0.96 to 1.0186. The tax on wages balances the budget in every year.
- **What it shows now.** A tax on capital of 35% lowers GDP by 0.96% in the long run (it was 2.07%), and one of 25% raises it by 0.87% (it was 1.87%). People born in 2040 gain 0.42% from the first and lose 0.50% from the second. They had been shown losing 1.45% and gaining 0.99%. With Social Security benefits at 35% of the average wage instead of 40%, they gain 0.99%, where the page had 3.26%.
- **The page.** A fifth long-run figure is the tax on wages that balances the budget. The page says when later generations go against the economy, and why. The bars by age had compared two long runs, and they now follow each generation from the year of the change. A note called every lower lifetime bill a gain. It now says that wages and returns count too.
- **The control for the payroll tax is gone**, because it never changed a result: the general tax on wages moves by as much the other way. An old link that carries a payroll rate still opens and says so, and `POST /olg` still takes the rate.
- **[METHODOLOGY](METHODOLOGY.md#overlapping-generations-model)** lists every input with its source or as an assumption, what each change does, and how far the results move with each assumption. It had said that the faulty start mattered for the size of the results and not for their direction. `tests/test_olg.py` recomputes the figures it gives for today's model.
- **A classroom exercise** on yearly and lifetime taxes asked students to run the removal of the Social Security cap in this model, which has one kind of household in each generation and cannot do that. It now asks for a change in benefits, and for what the model would need.
- **The older Streamlit app.** Its generational tab stopped with an error at the last table on every run.
- **The library's Penn Wharton-style pilot**, which no page shows, multiplied the model's own units by GDP, so its revenue feedback was about 60 times too large.
- **Removed:** the two older solvers, the path for households that expect nothing to change, and helpers that nothing used.
- **The gap note on a private insulin cap**, quoted in pull request 418, is published on the Audit page.

## 2026-12-26 — The four drug pages are scored against today's law

Record: [`planning/lanes/REVIEW_drug_pages_todays_law.md`](../planning/lanes/REVIEW_drug_pages_todays_law.md). Erratum `ERR-2026-026`. Figures are for FY2026–2035 unless a line says otherwise. No other proposal's score moved, and Build's starting packages did not change.

- **Insulin cap, +$7.0B → +$1.2B.** The old score counted Medicare's $35 cap, which has been law since January 2023 and was $5.5B of it. The page now scores the cap for private insurance alone, from January 2028, as in the Senate's bill (S. 4189). Its cost is booked as lost tax, because premiums rise and employer premiums are not taxed. The page is now called "Insulin Cap for Private Insurance".
- **Wider Medicare negotiation, −$41.8B → −$76.5B.** The old score showed the same amount in every year and gave the added drugs the first round's saving. The new one starts in 2029, the first year a wider limit could apply, and gives them what the second and third rounds saved, about twice as much per dollar of spending (Medicare's figures for [2027](https://www.cms.gov/files/document/fact-sheet-negotiated-prices-ipay-2027.pdf) and [2028](https://www.cms.gov/files/document/fact-sheet-negotiated-prices-ipay-2028.pdf)).
- **International reference pricing, −$801.0B → −$577.3B.** The prices Medicare already negotiates bring in about $224B of the old score.
- **Drug reform package, −$158.9B → −$75.3B.** It counted Medicare's insulin cap and a 10% discount from drug makers, worth about $124B, that has been law [since January 2025](https://www.cms.gov/newsroom/fact-sheets/final-cy-2025-part-d-redesign-program-instructions-fact-sheet). It now holds the two parts that would be new, wider negotiation and the private insulin cap, and is called "Drug Negotiation and Insulin Package". Links with the old names still work.
- **Two comparisons with CBO.** The same method puts the 2022 law's own negotiation program at −$94.9B over FY2022–2031, 3.7% under [CBO's −$98.5B](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf). That is no proof that the price cuts are right. CBO has since [lowered the cuts it expects](https://www.cbo.gov/publication/62549), and it gives no new total. A private insulin cap on the years of a 2022 Senate bill comes to +$1.5B, 80.1% under [CBO's +$7.3B](https://www.cbo.gov/publication/58299).
- **Averages.** The Real-policy checks go from 29.4% over 48 to **29.9% over 50**. With the two withdrawn rows put back, they go from 44.1% over 50 to 44.0% over 52. The site says that this second average uses the gaps the two rows had on the day they were withdrawn. It had read their latest gaps, and it now does what the site says.
- **Build.** The list price of the insulin cap goes from +$11.4B, which counted Medicare too, to CBO's +$7.3B for private insurance. The overlap note beside it moves from drug prices to the employer health exclusion.
- **Ask's note on Medicare** now gives CBO's newer view of the price cuts and says who already has a $35 insulin cap. It had said that the package held all three drug proposals, and it never held reference pricing.

## 2026-12-26 — The notebook, the README and the notes on methods and gaps describe the calculator as it is

Erratum `ERR-2026-025`. No score, list price, comparison or average moved. The notes were checked against the code and against the documents they cite, and most now have a test that recomputes their figures.

- **Example notebook** (`notebooks/example_usage.ipynb`). Written again. One cell raised an error, a tax cut had the wrong sign, and several published figures were out of date or credited to the wrong agency. `tests/test_example_notebook.py` runs every cell and checks its scores against the proposal pages.
- **README.** Its descriptions of tariffs, the state and generational models, the API and the data files were months old, its table of sensitivities had no source, and its list of Ask's limits was incomplete. `tests/test_readme.py` runs its code and recomputes the table.
- **`docs/METHODOLOGY.md`**, which the Methods page links to, still described methods the calculator had stopped using. The sections on the income base, dynamic scoring, credits, tax breaks, premium credits, drugs, states and the generational model now say what the code does. Claims about other models link to a page that makes them.
- **`docs/VALIDATION.md` and the records behind it.** Six records that no check uses did not match their documents. S. 4638 authorizes $923.0B and has $13.2B of direct spending ([CBO 60830](https://www.cbo.gov/publication/60830)), and the July 2025 law adds $3,394.4B ([CBO 61570](https://www.cbo.gov/publication/61570)). Six unscored tariff records are gone. The yearly amounts in the tax expenditure table were credited to the Joint Committee on Taxation, whose own list has other figures for most of them. The document prints both.
- **Notes stored with 25 comparisons** (`site_data/validation/scorecard.json`, the API's `/validation/scorecard` and the older app). They described older rules for the income base, the brackets and corporate receipts. The file and the API also called 26 rows a "Calibrated reconstruction", although 20 of them are tests. A row's `benchmark_kind` now describes only the outside document.
- **Seven notes that explain a gap on the Audit page.** All 55 were read against the calculator. The note on a 15% corporate rate said that a point of cut and a point of rise are priced alike, and a point of cut costs about 13% more here. The note on one more point for every bracket gave only the years as the reason for its gap, and the newer CBO projection is the larger reason. The two on Penn Wharton's capital gains estimates now say that the amount of gains is a typed-in $100B a year, where IRS data have $839.6B in 2022 and $670.8B in 2023. Two notes said that no score exists, and they now say that I found none. The note and the page on the 25% auto tariff gave one multiple for two published estimates, and they now give both figures. `tests/test_miss_explanations.py` recomputes the first three.
- **A check that explained itself wrongly.** `python scripts/cold_holdout.py --ordinary-base` scored every row on one CBO edition and one decade. On each row's own, the averages are 25.8% with capital gains in the base, 20.7% without and 11.0% as compared.
- **The validation appendix for papers** averaged 38 rows, about a third of them tuned to the figure they are compared with. It now covers all 116 comparisons, with one average for each kind of check.
- **`docs/ARCHITECTURE.md`** left out the website, the engine and the static export, and printed API answers from before a year of changes. `tests/test_architecture_doc.py` sends its two example requests and compares every number.
- **The older Streamlit app.** Its methods page is a short outline now. "CBO uses 0.25" had no source, two notes described rules the dynamic engines do not have, and a chart of tariff costs by income group showed the same typed-in figures for every tariff.
- **Low and high estimates.** The library's text report called them a 90% confidence interval. They add and subtract a set share of each year's effect, and no source gives that share.
- **Removed, because nothing used them:** sixteen constants, `EconomicModel.get_long_run_effects`, the premium credit module's household calculator, two wrong AMT breakpoints, `CBO_METHODOLOGY_NOTES` and `scripts/compile_requirements_lock.py`.
- **Four gap notes** quoted in pull request 413 are published: the 2017 child credit, the end of the SALT deduction, the AMT relief and the SALT cap.

Found and left for a change of their own: the dynamic view's crowding-out term works the wrong way for a proposal that lowers the deficit (up to about 10% of its revenue feedback); the generational model starts from a baseline that misses its own targets, and its payroll-tax control changes nothing; the two Penn Wharton capital gains rows run on a typed-in $100B of gains a year; two option checks on the employer health exclusion start from a typed-in $250B; and in the Python library a policy keeps the tax base it was first scored on, so changing its income threshold afterwards gives a wrong score. The website, the API and Ask build a new policy for every score.

## 2026-12-25 — Ask scores a reader's own tax change on the right base and leads with the calculator's figure

Erratum `ERR-2026-024`. No proposal's score, list price, comparison or average moved. What changes is the answer when a reader asks for the score of a tax change of their own. The calculator's figures below are for FY2026–2035.

- **What was wrong.** For most taxes Ask led with a published score, scaled to the reader's change, and many of those scores were written against older law. Six points off the corporate rate came back as +$141.0B. The figure behind it was the net cost of every business and international provision of the 2017 law. The site's own page on that cut gives **+$874.4B**, and [Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/lower-the-corporate-income-tax-rate-to-15/) gives +$1,104.6B for calendar 2027–2036.
- **Three taxes on the wrong base.** Capital gains, payroll and estate tax changes were priced on ordinary income. Two more points on capital gains read −$2,911.4B in the calculator's own run, under a headline of −$70.0B from CBO's 2018 volume. Ask now says **−$97.8B**, beside [CBO's −$129.0B for FY2027–2036](https://www.cbo.gov/budget-options/62992). Five more points on the estate tax read −$7,278.5B, and CBO expects the whole estate and gift tax to raise $388B over the ten years.
- **Short changes.** Two points on every bracket for three years came back as −$2,162.6B, which is a ten-year figure. It is now **−$709.7B**.
- **The calculator's figure leads.** Ask now gives the same score as the proposal pages, Tailor and the API, and sets the closest published scores beside it, with their years and links. It puts a published score in proportion to the reader's number of points, up to two and a half times its own size. A published score leads only when the calculator is more than a factor of two from every one put in proportion. This reverses the rule in the redesign plan, which had the published score lead. Eleven option checks now cover changes to ordinary rates, with an average gap of 12.6%, and four cover surtaxes, at 6.5%.
- **Only scores on today's law.** They are nine alternatives from [CBO's December 2026 volume](https://www.cbo.gov/publication/62259) and Tax Foundation's July 2026 scores of a 28% and a 15% corporate rate. They have a list of their own, so a record added for the accuracy checks no longer moves the figure a reader gets.
- **What Ask declines, with the reason:** a change to the estate tax, a payroll tax that starts at an earnings level, and a cut that would take the 0% rate on gains below zero. For the first two it names the proposals the site has scored.
- **Ask can find the site's proposals.** Its search reads the 61 proposals beside the notes, but their folder never reached the server that runs Ask on the website, so it found the notes alone. The build now copies the folder, and a test searches the copy.
- **A record corrected.** The record of the 2017 law's corporate rate cut held $329B, the net figure above. It now holds the [Joint Committee on Taxation's line for the rate itself](https://www.jct.gov/publications/2017/jcx-67-17/), $1,348.5B. No check uses it. The field `CBOScore.assistant_anchor_eligible` is gone.

## 2026-12-25 — Wording corrections on every proposal page

Errata `ERR-2026-022` and `ERR-2026-023`. No score, list price, comparison or average moved.

- **Two wrong credits on Audit.** It credited the $220B for repealing the corporate minimum tax to CBO and the −$650B for a 60% tariff on China to Tax Foundation. The figures and the links were already the Joint Committee on Taxation's and the Committee for a Responsible Federal Budget's. A test now compares each row's credit with its source record.
- **Two pages renamed.** "Warren Ultra-Millionaire Surtax" scored a 3-point surtax on income, and Senator Warren's bill is a yearly tax on net worth, so the page is now "3-Point Surtax on Income Above $2M". "Middle Class Tax Cut" takes 2 points off taxable income above $50,000, and by the page's own table 92.5% of the money goes to the highest-income fifth, so it is now "2-Point Rate Cut on Income Above $50K". Addresses do not change, and links with the old names still work.
- **Where every proposal stands.** Sixteen of the 61 proposals had no legal status. Each now has one, checked against the bill, budget or agency document its note names. Eight are marked **hypothetical**, because they were designed for the calculator. The insulin page says that Medicare's part of the cap has been law since January 2023 and is most of the score.
- **Descriptions.** The seven generic rate pages, the archived pages and the drug pages now say in plain words what the proposal does first. The archived page on the 2017 estate exemption described a method its score does not use, and now says that the score is a tenth of CBO's $167B in every year. An archived page says so in its first line. Five pages on parts of the 2025 law that end early now open with the proposal, and today's law comes second.
- **Error ranges.** The note on why a page has no range used names from this repository. It now uses the names the Audit page gives its groups of checks. Two Social Security pages said that no check covers a change in benefits. One does, the 2024 law that ended two reductions in benefits, but it starts from CBO's own yearly cost, so it does not test how those pages are worked out.
- **Amounts "a year".** Fifteen live proposals change nothing in the first one to four years. Their pages now say that the yearly average covers all ten. Tailor gives the size of a short change over the years it applies. Eighteen pages say that one yearly amount is repeated ten times.
- **Scores that are one figure a year.** Social Security benefits, drug prices, carbon taxes and clean-energy credits had two empty revenue columns in the year table, with the whole effect under "Outlays and other". The empty columns are gone. The archived clean-energy pages no longer call a tax credit a change in spending. The pages on money for the IRS list the spending multiplier beside the tax multiplier, because the score uses both.
- **Who pays.** On ten pages, business losses take the lowest group's combined income below zero. Its tax rates now read "n/a".
- **Published scores.** Each proposal page links the document that prints its published score. Build gives the years beside each published figure whose source states them. A published score's date and years are written the same way on every page.
- **What an archived score is measured against.** On three archived pages, the sentence beside the published score said that the score above it is measured against this site's baseline. It now names the older law. In lists, the two archived foreign-income proposals are now marked "Scored against pre-2025 law", as the other archived ones were.
- **Charts.** Of the 271 vertical axes on the proposal pages, 93 rounded their labels, so the steps looked uneven or repeated. Every step is now even and printed exactly.
- **Layout on wide screens.** A block in the stylesheet was left open on 15 December, so the layout rules for the glossary, the guided lab and the guide "How to read this page" applied on phones only. They apply at every width again, and a test fails when a block is left open. Notes no longer touch the tables and cards above them.
- **Audit** says how its 116 rows divide into groups, and its chart names each option check. The log of CBO's December 2026 test gives its reasons in plain sentences and links the record of each study. It had said that the revenue from a point of corporate rate did not change with CBO's newer receipts. That revenue fell by 7.1%, and the factor for tax credits is what did not change.
- **Published estimates.** The page no longer claims to list every proposal with a published figure. It lists six, and 43 proposal pages have one. It now says when a score starts from older law or from 2024's tariffs. The two estimates that set the corporate factor are marked "used to set the calculator".
- **Groups of checks.** Some pages still called the groups "tiers", and now every page says groups. The word stays in the code, the API and the exported data.
- **Other scoring models.** Each reason a pilot model has no figure is now one plain sentence.
- **Smaller corrections.** Methods described a second way of scoring the corporate rate that no page uses. The glossary's formula for a static estimate multiplies by the *average* income above the threshold. The St. Louis Fed's data feed the table of who holds the debt, and no score uses them. Where a number is my own assumption, the tables on Methods now say so and no longer leave its source blank. "Show the working" says which steps count revenue and which count the deficit. The notes on CBO's December 2026 release say "I", as the rest of the site does.
- **API and site data:** `status` has the new value `hypothetical`. In `site_data/presets/<id>.json`, `derivation.totals.outlays` is null on the three clean-energy credit pages. In `site_data/views/<id>.json`, a group whose combined income is below zero has no `pct_of_income`, `baseline_etr` or `new_etr`. In `site_data/validation/cbo2027_blind.json`, each row has `study_record`, the file that records the study of its gap, or null.

## 2026-12-25 — The labels behind Build's starting packages have sources and stay current

Record: [`planning/lanes/REVIEW_values_labels.md`](../planning/lanes/REVIEW_values_labels.md). No score, list price, comparison or starting package's total moved.

- **What was wrong.** A fixed rule picks Build's starting packages from labels on each proposal, and one label says who pays. The labels were last written on December 21, before ten merges that changed scores or tables, and nothing checked them. The share that divides progressive from regressive, 45%, had no source, and neither did four of the typed shares behind the labels.
- **The dividing line** is now the highest-income fifth's share of income after taxes among the people a cost was measured on: about **60%** of the income in the calculator's own tables of tax returns, **56%** of families' ([Treasury, January 2025](https://home.treasury.gov/system/files/131/The-Cost-and-Distribution-of-Extending-Expiring-Provisions-of-TCJA-01102025.pdf)) or **48%** of households' ([CBO, 2019](https://www.cbo.gov/publication/58353)).
- **The same fifths as the proposal pages.** The labels had read the calculator's tables for returns of $170,000 or more, which is about an eighth of them.
- **Proposals with no table by fifth:** tariffs and carbon taxes 40% → **38.6%**, the premium tax credits 5% → **5.6%**, the estate tax 100% → **90%**. The 85% for money for the IRS stays and is marked as an assumption.
- **Labels that change.** Taxing gains at death goes from strongly progressive to **progressive**, and so does extending the car-loan interest deduction. The cap on insulin costs now adds spending, because it costs money. Three archived clean-energy proposals become **neutral**.
- **Starting packages** hold the same policies. Taxing gains at death moves down the list in three of them.
- **On Build,** "Why these choices?" now says how I judge who pays.
- **Kept current.** A test derives every label on each run and fails when the committed file is out of date. `scripts/derive_policy_tags.py --report` prints without writing, as it had promised.

## 2026-12-24 — A score set from an existing figure no longer counts as a test

Record: [`planning/lanes/REVIEW_older_figures.md`](../planning/lanes/REVIEW_older_figures.md). Erratum `ERR-2026-021`. No live proposal's score moved.

- **The error.** The page on repealing the SALT cap said that the calculator was 1.1% from Penn Wharton's $1,169.0B. That check ran an amount typed in to match another of Penn Wharton's figures, while the page's score comes from tax returns. With the page's method the gap is **31.0%**. The worked comparison told reporters that most of the gap was the choice of starting law, which explains $66B of the $429B.
- **The SALT page** is now compared with [Tax Foundation's July 2026 estimate](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction-cap/), which starts from today's law: +$916.3B, and the calculator reads **14.2%** under it. The page's score stays at +$740.3B. The method has two known faults that push it down. It uses the state and local taxes of 2023 as they were, and it leaves out people who would start to itemize without the cap.
- **Eleven more comparisons** were called "never tuned to their answers", although their amounts had been set by hand to reach an existing figure for the policy. Most of those figures had since been replaced by better ones, so the gap printed was the distance between two outside figures.
- **Worked out now:** the SALT cap on the older law, 1.1% → **31.0%** under Penn Wharton; ending the SALT deduction, 22.3% → **33.5%** under CBO; ending the mortgage deduction, 30.2% → **33.4%** under Tax Foundation; the childless credit, 9.5% → **8.7%** over the Treasury; extending the 2017 child credit, 13.4% under → **15.4%** over the Tax Policy Center; extending the 2017 AMT relief, 66.8% → **37.0%** under CRS.
- **Counted with the tuned rows now,** at the gaps they had: the ACA premium credits (4.5%), the $50 carbon tax (8.6%), repealing the clean-energy credits (8.0%), the charitable limit (12.5%), and the 2025 budget's foreign minimum tax (38.4%) and whole foreign-income package (44.1%). Their pages say that the amount was set from an existing figure.
- **Proposals, FY2026–2035,** all three archived: the child credit extension +$600.0B → **+$799.6B**, the AMT relief +$450.9B → **+$855.3B**, and the 2017 law without its SALT cap +$5,049.0B → **+$5,119.3B**. With economic feedback and interest, +$676.9B → **+$902.8B**, +$507.1B → **+$961.1B** and +$5,781.9B → **+$5,861.1B**.
- **How.** The two credits are worked out family by family on the Census Bureau's survey, matched to tax returns. The AMT relief comes from the Tax Policy Center's projection of who would have paid the tax and how much. The two SALT rows use state and local taxes from tax returns, each on the law its published figure starts from. The 2017 law without its SALT cap adds Penn Wharton's yearly cost of ending the cap to the published amounts for the other parts.
- **Averages.** Real-policy checks go from 53 at 28.2% to **48 at 29.4%**, and over the 46 with a published figure from 28.7% to **29.6%**. Tuned rows go from 16 at 4.1% to **22 at 8.2%**, and over the 18 with a published figure from 4.6% to **9.1%**. The 44 option checks do not move. The second tuned average, which put back the rows whose target had changed, is gone, because those rows now stay in the group.
- **Tuning stress test:** 31.6% → **31.5%** over 19 rows. Only five of them still have an amount to take away, and those five average **51.5%**. The Audit page now gives both.
- **What counts.** Published comparisons go from 107 of 115 to **108 of 116**.
- **List prices on Build:** repealing the SALT cap +$1,169.0B → **+$916.3B**. No starting package changes.
- **An assumption without a source.** The two live SALT pages say that 5% of their score is an allowance for how people and states respond, and that I found no source for its size.
- **The older app** had called most proposals with a comparison a "calibrated reference", and it credited JCT with a figure for the employer health cap that I found in no JCT document. Both are corrected.
- **Shared images:** the image of a shared page shows the calculator's figure beside the published one. Where the amount was set from an existing figure, the image now says that this is no test.
- **Methods page:** the section on the ACA premium credits described a comparison of each household's premium with its income, which no score uses. It now says how the two scores are made: ending the credits starts from CBO's projection of their cost, and bringing back the enhanced credits repeats a yearly amount set by hand. The section on tax credits and the glossary's entry on the stress test are brought up to date too.
- **Names:** "Repeal SALT Cap ($1.17T)" is now "Repeal SALT Cap ($916B)". Old links still work.
- **API and site data:** in `site_data/validation/evidence.json`, `fitted_held_in_place` is gone, and `leave_one_out` gains `held_out_n` and `held_out_mean_abs_error`. In the scorecard, `calibrated_to_target` stays true for a row whose target has changed since its amount was set. The scorecard gains the row `salt_cap_repeal_current_law`.

## 2026-12-24 — Money for the IRS is scored with CBO's published method

Record: [`planning/lanes/REVIEW_irs_funding.md`](../planning/lanes/REVIEW_irs_funding.md). Erratum `ERR-2026-020`.

- **The error.** Three pages multiplied money for the IRS by six numbers that have no source, and $5B a year for audits came out at almost four times the score of $16B a year for enforcement in general. The page on the 2022 law set its own figure, which is after the $80B cost, beside CBO's −$180.4B, which is before it, and gave a gap of 4.7%. With both after the cost, the gap was 87%.
- **Proposals, FY2026–2035:** the 2022 law's money −$188.9B → **−$133.4B** (archived), $5B a year for audits −$236.1B → **−$84.8B**, and the page on doubling enforcement, −$60.3B, which now restores the IRS's money, **−$103.7B**. With economic feedback and interest, −$212.4B → **−$160.8B**, −$265.4B → **−$97.0B** and −$67.9B → **−$124.1B**.
- **Designs.** "Double IRS Enforcement" was $16B a year on top of the 2022 law's money, most of which later laws have taken back. The page now scores the Stop CHEATERS Act (S. 4298, April 2026): $83.7B over six years, each amount a year later than in the bill because fiscal 2026 is over. The page on audits keeps $5B a year and starts in FY2027. It no longer gives audits of high-income people a higher return, because CBO's return already assumes that the IRS looks mainly at them and at corporations.
- **How.** `fiscal_model/enforcement.py` follows Box 1 of [CBO's February 2024 report](https://www.cbo.gov/system/files/2024-02/59972-IRS-Rescissions.pdf). A dollar for enforcement brings in $6.40 of tax over several years, less as the money grows and as taxpayers adapt, and new staff bring in a quarter of the full return in their first year. The report leaves three points open. Its own three examples settle them, and each page gives the range of the other choices.
- **Tests:** on six other CBO estimates the calculator's extra tax is **12.9%** away on average and 27.4% at most (`scripts/irs_funding_tests.py`). CBO made those estimates with earlier versions of its method, so they show that the calculator applies the rules much as CBO does. They say nothing about whether the rules are right.
- **Comparisons,** all after the cost of the money: the 2022 law reads **6.7%** over CBO's −$100.8B. The plan in the President's 2025 budget, which has no page, reads **30.1%** under its −$236.7B, because the Treasury expects more tax from each dollar than CBO does. The Senate bill, at −$103.7B, is inside the −$100B to −$200B that the Committee for a Responsible Federal Budget gives. In the averages it counts as **3.7%** from the smaller end. The range is rough, so neither is a sign of accuracy.
- **A published range is shown as a range.** The committee gives no single figure for the bill. Its page, the sentence to quote, Build, Compare and Ask print both ends and say that the calculator's figure is inside, with no percentage. It is the only proposal whose source prints a range and nothing else.
- **What counts.** Published comparisons go from 105 of 114 to **107 of 115**.
- **Averages.** Real-policy checks go from 52 at 29.7% to **53 at 28.2%**, and over the 50 with a published figure from 29.2% to **28.7%**. All of the change comes from the IRS rows, which were two at 43.5% and are three at 13.5%. Tuned rows, the 44 option checks and the leave-one-out test do not move.
- **List prices on Build:** the IRS page −$60.3B → **−$100.0B**, now with a published source, and, for links to the archived 2022 law, −$180.4B → **−$100.8B**. No starting package changes.
- **A later law.** The scores start from CBO's February 2026 projection of what the IRS will spend, which counts laws passed by January 14, 2026. Congress took back another $11.7B on February 3. The two live pages say how far that could move them.
- **A wrong citation.** The page on audits credited CBO's results for $20B and $40B to publication 59972 and FY2024–2034. They are in publication 56422, from July 2020, for 2021–2030.
- **Names:** "IRA Enforcement Funding (-$180B)" is now "IRS Funding in the 2022 Law (-$101B)", "Double IRS Enforcement" is "Restore IRS Funding", and "High-Income Enforcement" is "Add $5B a Year for IRS Audits". Old links still work.
- **API and site data:** `outlays` in the `derivation` block of `site_data/presets/<id>.json` is filled for these three, and `final_effect` is outlays less revenue. Where a source prints only a range, both ends are in `cbo_range` (the API's list of proposals and `site_data/build-catalog.json`), in `own_row_range_billions` in the credibility block, and in new snapshots. New files are `fiscal_model/data_files/irs_funding/`, with CBO's projections, its estimates and the bill's amounts, and `scripts/fetch_irs_outlays.py`, which rebuilds the projections from CBO's own data.
- **Explore's list** fits the window on tablets and small laptops again. It had run up to 60 pixels past the edge since December 23.

## 2026-12-24 — A comparison figure counts as published only when a document prints it

Record: [`planning/lanes/REVIEW_source_labels.md`](../planning/lanes/REVIEW_source_labels.md). Erratum `ERR-2026-019`. No calculator score moved.

- **The error.** For eleven of the 114 comparisons, no document prints the figure the calculator was compared with. Nine of them counted as published, and six proposal pages named an agency, a think tank or a budget proposal as the source. The page on ending the ACA premium credits offered "CBO's published score is -$1,100.0B" as a sentence to quote.
- **Two do have a published score.** The 25% steel and aluminum tariff moves from −$60B to Tax Foundation's **−$123.9B** (March 2025), and the calculator reads **73.4%** over it, where the page had said 258.1%. The child credit extension moves from +$600B to the Tax Policy Center's **+$692.8B** (May 2025), and the calculator reads **13.4%** under it, where the page had said 0.0%.
- **A caution about the tariff figure.** It comes from a copy of a page that Tax Foundation has since rewritten, and it may be a misprint. About $143B would fit the rest of its list, and the gap would then be 50%. The page says so.
- **Six pages give no gap.** Ending the ACA premium credits, the 28% limit on charitable deductions, Pillar Two, doubling IRS enforcement, expanding drug price negotiation and international drug prices now say what I looked for and did not find, and link the closest published figures. On two of them the calculator is far from the closest one, and the page says how far.
- **List prices on Build:** ACA premium credits −$1,100.0B → **−$840.8B**, charitable limit −$200.0B → **−$174.9B**, IRS enforcement −$340.0B → **−$60.3B**, steel and aluminum tariff −$60.0B → **−$123.9B**, and, for links to archived proposals, Pillar Two −$80.0B → **−$61.2B** and the child credit +$600.0B → **+$692.8B**. A policy without a published score is listed at the calculator's own figure and says so. No starting package changes.
- **What counts.** Published comparisons go from 112 to **105 of 114**. The other nine rows stay on the Audit page and in the averages, and a second average without them is printed beside the first.
- **Averages.** Real-policy checks go from 51 at 33.6% to **52 at 29.7%**. Almost all of that fall, 3.6 of 3.9 points, is the new comparison figure for steel, so it says nothing about the calculator. Over the 48 rows with a published figure the average is **29.2%**. Tuned rows go from 17 at 3.8% to **16 at 4.1%**, because the child credit row left them, and read **4.6%** over the 13 with a published figure. The leave-one-out test goes from 32.5% to **31.6%**. The 44 option checks do not move.
- **Pages that described their score wrongly.** The child credit extension said its score came from families in the Census survey, and it repeats $60B a year. The page on drug price negotiation said 50 drugs, and the design is 50 a year. The page on doubling IRS enforcement now says that its score is what is left after the money is paid for.
- **Where outside scorers disagree,** on the Audit page, names who made each estimate and lists a policy only when two different scorers have published a figure for it. It had credited Yale's estimate of the reciprocal tariffs to CRFB, which reprinted it, and had shown JCT's two Pillar Two scenarios as if two scorers disagreed.
- **Two lines that were not so.** On the five tariff pages, "Why the estimates differ" said that the check answers a different question, because it starts a year before the page does. That moves the figure by less than a tenth of a percent, so the row is gone. Nine archived pages said what the policy counts at in Build's sum of list prices, and Build leaves archived policies out of its totals, so that line is gone too.
- **Ask** passes on the reason and the closest published figures where a policy has no published score.
- **Names:** eight proposals no longer carry a dollar figure in their name in the API, in Ask and in the older app. Old links still work.
- **API and site data:** new fields are `target_is_published` on every scorecard row, `unpublished_entries` beside `published_entries`, `cbo_published` in the API's list of proposals, and `no_score_reason` and `closest_published` in the credibility block. `published_entries`, and `is_published_score` in new snapshots, follow the new rule. `withdrawn_target_billions` is gone from `site_data/build-catalog.json`.

## 2026-12-23 — Build's starting packages do what their cards say

Record: [`planning/lanes/REVIEW_starting_packages.md`](../planning/lanes/REVIEW_starting_packages.md). Erratum `ERR-2026-018`. No calculator score, comparison or accuracy figure moved.

- **The error.** The Small government card said "no new taxes", and its package has held tax increases in every version since the site's first on October 29. The latest had two, ending the Social Security tax cap and limiting the employer health exclusion, which made up 44% of it. Growth-first promised a broader tax base and had no policy that broadens one. Generational steward named the generations model and phased reforms and used neither.
- **Starting packages on Build:** deficit hawk −$7,744.7B → **−$9,047.2B** (78% of its target), small government −$6,177.7B → **−$5,963.9B** (51%), growth first −$3,313.1B → **−$5,439.0B** (69%), egalitarian −$6,467.3B → **−$5,734.6B** (97%), generational steward −$8,063.6B → **−$9,111.8B** (78%).
- **Small government** now holds only spending cuts, defense included.
- **Commitments.** A position can rule options out, and three commitments are new: no tax increases (Small government), no higher tax rates on earnings and profits (Growth-first), and no Social Security cuts that fall only on future retirees (Generational steward). Egalitarian now also rules out cuts to Social Security benefits. "Middle-class taxes" covers payroll taxes on wages below the cap, which it did not. Growth-first gives no view on the size of government on its card, so its setting is now neutral.
- **Spending cuts from CBO's December 2026 volume.** Build had taken all ten from the December 2024 one. Nine now carry the new figures, and seven options join them, so Build goes from 60 rows to 67.
- **List prices on Build:** defense −$959B → **−$1,751B**, Medicare Part B premiums −$510B → **−$575B**, Medicare Advantage −$489B → **−$524B**, VA disability −$384B → **−$511B**, education and transportation grants −$339B → **−$353B**, chained CPI −$278B → **−$301.2B**, Social Security retirement age −$94.7B → **−$127.1B**, international affairs −$187B → **−$106B**, national service −$10.3B → **−$10.4B**.
- **New on Build:** Medicaid caps per enrollee **−$728.6B**, a uniform Social Security benefit for new beneficiaries **−$664B**, Medicaid without the 50% floor **−$650.5B**, Social Security benefits for high earners **−$212B**, hospital outpatient payments **−$183B**, graduate medical education **−$140B** and 340B hospital drugs **−$101B**. The two Medicaid options cannot be picked together, and neither can the two Social Security benefit options.
- **Which list prices a package may use:** only a figure that a document gives for the policy. Ending the ACA premium credits (−$1,100B) and the charitable limit (−$200B) drop out. Both can still be ticked by hand.
- **When a package is finished:** once 95% of the gap is closed, the rule no longer adds a policy that none of the settings favors.
- **Reasons.** Each pick says how much of the gap it closes and which setting put it there. A policy that adds to the deficit says how much it adds, where the old sentence had a tax cut that "raises 14% of the gap". The line under the cards names what the position rules out.
- **Totals.** A starting package opens on the list prices it was chosen on. The page had led with the calculator's total as soon as it scored one of the policies, which for Growth-first is two of twelve. When the two totals point opposite ways because the calculator leaves policies out, the note now says so.
- **Overlaps.** The note on policies that act on the same program names them together, program by program. As a list of pairs it stopped after three, and the new Small government package has ten.
- **Social Security trust funds.** The line under a package names each option it cannot count. Two of the new benefit options have no matching table from Social Security's actuaries, and neither does a retirement age of 70.
- **Links:** a row without a page on this site links the page that prints its figure.
- **Classroom:** the exercise on values quotes the new packages, and its second question asks what a commitment costs.
- **Site data:** in `site_data/values.json`, `off_limits` and `off_the_table` replace `protected` and `summary`. Rows in `site_data/build-catalog.json` gain `source_url`.
- **Names:** spending options no longer carry a dollar figure in their name, and "Reduce Selected Nondefense Discretionary Spending" is now "Cut Education and Transportation Grants to States by a Third". Old links still work.

## 2026-12-23 — Four typed-in scores are replaced

Record: [`planning/lanes/REVIEW_typed_in_pages.md`](../planning/lanes/REVIEW_typed_in_pages.md). Errata `ERR-2026-016` and `ERR-2026-017`.

- **The error.** Four live pages showed a score nobody had worked out. Each repeated a yearly amount typed into the code so that ten years added up to a figure on file. The $50,000 cap on the employer health exclusion was set to reach a 2008 CBO score of a much lower cap. The page on gains at death exempted $1 million a person, but its total was four times what the calculator gets for that tax. The other two repeated estimates made on older law.
- **Proposals, FY2026–2035:** employer health limit −$449.5B → **−$524.8B**, gains at death −$523.5B → **−$368.0B**, childless EITC +$178.0B → **+$145.9B**, net investment income tax −$250.0B → **−$300.3B**. With economic feedback and interest, −$503.7B → **−$578.4B**, −$586.4B → **−$411.9B**, +$200.4B → **+$164.3B** and −$280.9B → **−$338.8B**.
- **Designs.** Each page now takes a design that was scored in December 2026: CBO's Option 41 (income tax on employer health contributions above the median premium, from 2030), Option 47 (gains taxed at death, no exemption) and Option 56 (the investment tax on active owners' profits, from 2027), and Tax Foundation's 2021 childless credit with its amounts raised for prices.
- **How.** The health limit starts from what JCT says the exclusion costs and works out the share of premiums above the limits (`fiscal_model/employer_health_limit.py`). Gains at death come from the wealth of people who die, as in the CBO option check that already used that method. The childless credit is compared with today's, family by family, on the Census Bureau's survey. The calculator has no data on active owners' profits, so the investment tax repeats CBO's yearly estimate and the page says so.
- **Comparisons:** the health limit reads **20.6%** under CBO, gains at death **48.3%** under CBO, and the childless credit **2.5%** over Tax Foundation. The gap on gains at death is mostly about how much gain there is to tax: JCT, which estimated CBO's option, puts it at about twice the calculator's level and the Treasury close to it.
- **Three other pages named the wrong comparison.** The $50 carbon tax said no published score of the design existed. Tax Foundation published one in 2019, and the calculator reads **8.6%** under it. The $25 carbon tax quoted a 2022 CBO figure and now quotes December 2026's. The repeal of the corporate minimum tax now gives Tax Foundation's 2026 estimate beside JCT's. Those three scores do not move.
- **What counts as a test:** real-policy checks go from 47 to 51, mean 34.8% → **33.6%**, because three of the four rows that join sit below the mean. The $50 carbon tax leaves the tuned rows, which go from 18 to 17, mean 3.7% → **3.8%**. The 44 option checks do not move.
- **List prices on Build:** health limit −$450.0B → **−$825.7B**, gains at death −$500.0B → **−$757.5B**, childless EITC +$162.6B → **+$143.2B**, investment tax −$250.0B → **−$342.2B**, $50 carbon tax −$1,700.0B → **−$1,877.0B**.
- **Starting packages on Build:** deficit hawk −$7,395.0B → **−$7,744.7B**, small government −$5,500.8B → **−$6,177.7B**, egalitarian −$6,117.6B → **−$6,467.3B**, generational steward −$7,338.2B → **−$8,063.6B**. A published estimate that covers fewer than five of a package's ten years now stays out, which keeps out the 2019 carbon tax figure.
- **Error ranges:** a design that changes no tax rate shows a range only if the option checks test at least three such designs. The gains-at-death page therefore shows none.
- **Years compared.** Fourteen proposal pages said the calculator had been compared with the published score "on that score's own terms". Twelve of those comparisons cover other years: the page on the SALT cap, for one, sets a run on FY2026–2035 beside a Penn Wharton figure for FY2025–2034. The other two quote a figure whose years are not recorded. These pages, Explore, Compare, the audit table, the worked example and Ask now say which years each side covers. No score and no gap moves.
- **API and site data:** every scorecard row records the years its run covered (`scored_window`), and a proposal carries them as `own_row_scored_window`.
- **Names:** "Cap Employer Health Exclusion", "Eliminate Step-Up Basis" and "EITC Childless Expansion" are now "Limit the Employer Health Exclusion", "Tax Gains at Death" and "Expand the Childless EITC". Old links still work.

## 2026-12-23 — Corporate rate changes start from CBO's newest receipts

Record: [`planning/lanes/REVIEW_corporate_receipts.md`](../planning/lanes/REVIEW_corporate_receipts.md). Erratum `ERR-2026-015`.

- **The error.** The two corporate pages said their scores were changes from CBO's February 2026 baseline. They were worked out from the corporate taxes CBO projected in February 2024, and so was any corporate rate change in Tailor, Ask and the API. The newer projection is 7.0% lower over FY2026–2035.
- **Proposals, FY2026–2035:** a 28% rate −$968.8B → **−$899.6B**, and a 15% rate +$941.7B → **+$874.4B**. With economic feedback and interest, −$923.7B → **−$845.9B** and +$924.4B → **+$847.1B**. Corporate rate changes in Tailor, Ask and the API fall by 7.1%.
- **Names:** "Biden Corporate 28%" is now "Raise the Corporate Rate to 28%", and "Trump Corporate 15%" is now "Cut the Corporate Rate to 15%". Old links still work.
- **Comparisons:** both pages are compared with Tax Foundation's July 2026 estimate of the same change. The calculator is **32.0%** below it for a 28% rate and **15.6%** below it for a 15% rate. The 28% page had used a Treasury figure from March 2024 that also counts a higher tax on foreign profits, and the 15% page two estimates from 2024. Tax Foundation's estimate of a 28% rate rose by half in those two years, and its pages do not say why.
- **What did not change:** how much a point of rate raises for each dollar of taxes CBO projects, the three older corporate rows, the tuned rows and the 44 option checks. Real-policy checks go from 45 to 47, mean 35.2% → **34.8%**, because both new rows sit below the mean.
- **List prices on Build:** −$1,347.0B → **−$1,410.0B** and +$673.0B → **+$1,104.6B**.
- **Starting packages on Build:** deficit hawk −$7,332.0B → **−$7,395.0B**, egalitarian −$6,054.6B → **−$6,117.6B**, generational steward −$7,275.2B → **−$7,338.2B**, growth first −$3,744.7B → **−$3,313.1B**.
- **Classroom:** the exercise on who bears the corporate tax quotes the new score, about $900B over ten years.

## 2026-12-23 — The foreign-income proposals are scored against today's law

Record: [`planning/lanes/REVIEW_foreign_income.md`](../planning/lanes/REVIEW_foreign_income.md). Erratum `ERR-2026-014`.

- **The error.** Four proposals about the foreign income of American companies said their scores were changes from CBO's February 2026 baseline. They were scored on the tax rules that the July 2025 law replaced. Two of the numbers behind the GILTI score had been set to reach a $280 billion figure that nobody published.
- **Proposals, FY2026–2035:** foreign profits at the full rate −$230.3B → **−$292.0B**, and the end of the export deduction (FDII) −$110.7B → **−$211.8B**. The first page also changes its design, from the Biden budget's country-by-country tax to the option CBO published in December 2026. Country by country it would raise $422.4B.
- **Archived:** adopting Pillar Two, and the Biden international package. The calculator does not score either on today's law.
- **How.** Both scores start from what JCT says today's two deductions cost. For foreign profits the calculator works out the foreign tax that companies could credit. For export income it takes off 17% for profit that companies would report in other countries.
- **Comparisons:** **36.1%** under CBO's Option 52 and **33.6%** over Tax Foundation's Option 64. Real-policy checks go from 43 to 45, mean 35.3% → **35.2%**. The tuned rows and the 44 option checks do not move.
- **List prices on Build:** −$373.9B → **−$467.6B** and −$158.0B → **−$166.6B**. The two proposals can now be picked together, and either one replaces the archived package. Beside a corporate rate change, both are worked out again at the new rate.
- **Starting packages on Build:** deficit hawk −$7,410.0B → **−$7,332.0B**, egalitarian −$6,132.6B → **−$6,054.6B**, generational steward −$7,439.8B → **−$7,275.2B**.
- **Ask:** the note on foreign income gave the rates before 2026 as current and listed comparison figures that this repository had replaced in September. It is rewritten from documents that were opened, and a test compares its figures with the live scores.

## 2026-12-23 — The household proposals are scored against today's law

Record: [`planning/lanes/REVIEW_todays_law.md`](../planning/lanes/REVIEW_todays_law.md). Erratum `ERR-2026-013`.

- **The error.** Every proposal page names CBO's February 2026 baseline, which contains the July 2025 tax law. Four proposals were scored from older law anyway, because each repeated a typed-in yearly amount: the 2021 child credit, a $3.5 million estate exemption with a 45% rate, ending the estate tax, and repealing the individual AMT. The SALT deduction's list price was a December 2024 estimate on a law where the cap had lapsed. IRS funding was marked as law in force after Congress had taken back $53.5B of it, and the clean-energy extension assumed credits that no longer run to 2032.
- **Proposals, FY2026–2035:** child credit +$1,600.0B → **+$700.4B**, estate exemption and rate −$450.0B → **−$431.7B**, estate repeal +$350.0B → **+$352.0B**, AMT repeal +$450.9B → **+$73.1B**. The two estate totals barely move, but the old ones were a rounded 2021 score of a broader bill and a guess.
- **How.** The child credit compares the two credits family by family in each year, on the Census Bureau's survey at its own weights. The estate proposals start from what CBO projects the tax to collect and add Tax Policy Center counts of estates below today's exemption. An AMT repeal costs what CBO projects the AMT to collect.
- **Comparisons:** the child credit is compared with Tax Foundation's December 2026 estimate for the same design (**5.0%** over), the AMT repeal with Tax Foundation's (**72.5%** under, and its page does not explain the difference), and the estate cut with JCT's 2021 score of a broader bill, on the law and years JCT scored (**22.9%** under). Estate repeal reads 1.1% under Tax Foundation, which compares two projections and says little about the calculator.
- **What counts as a test:** the estate row had repeated its own target, so it leaves the tuned rows, which go from 19 to 18, mean 3.5% → **3.7%**. Real-policy checks go from 40 to 43, mean 35.7% → **35.3%**. The 44 option checks do not move.
- **List prices on Build:** child credit $1,600B → **$553.2B**, estate −$450B → **−$429.6B**, AMT $450B → **$271.1B**, SALT elimination −$1,621.0B → **−$207.2B**. IRS funding and the clean-energy extension move to the archived group and leave a package on today's law.
- **"Who pays" for the child credit** splits the total with the score's own families, one fifth of families at a time. The lowest fifth gets 22.6% of it. The old table said 5.6%, because the household file it used has lost most families that file no return.
- **API:** in `site_data/views/`, a table built from a score's own families has `engine: "score"`, counts families instead of returns, and has no tax rates and no deciles.

## 2026-12-23 — Every "Who pays" split has a source

Record: [`planning/lanes/REVIEW_distribution_sources.md`](../planning/lanes/REVIEW_distribution_sources.md). Erratum `ERR-2026-012`. No score, comparison or list price moved.

- **The error.** The site, the README and the API said the "Who pays" method was checked against seven published CBO and JCT tables. Of the documents cited, four are about something else, one cannot be found and one has different figures. Five of the seven checks also tested shares typed into the code, and two of those read back the shares they were compared with. Those accuracy figures (0.00 to 5.65 points) are withdrawn.
- **Seven pages** showed a split with no source. The 2017-law extension, with and without the SALT cap, now shows the Treasury's published table. The corporate rate at 28% and at 15% shows the Joint Committee on Taxation's, as does any corporate rate on Tailor. The 28% limit on charitable deductions is computed from what each IRS income class deducts. The $50,000 health insurance cap and the taxing of gains at death have no table, because no one has published one for those designs, and their pages quote CBO's split of the whole tax break.
- **Largest moves.** Full extension, top tenth's share: 46.2% → **59.5%**. Corporate rate, returns above $1 million: 34.2% → **23.1%**. Charitable limit, the same returns: 49% → **91%**.
- **Four real tests.** The household calculation is compared with four published tables it had never been compared with. Average gaps: 0.9 share points for the 2017 law's rates, 1.7 for its child credit, 3.3 for the 2021 payments and credits, and **6.9** for ending the SALT cap. In the last one it gives returns of $1 million and over 29% of the tax cut, where the Joint Committee gives them 52%. The Methods page shows all four, and both SALT pages carry a warning.
- **Site:** a published table appears only in its source's own income groups, with a link to the document.
- **API:** in `GET /benchmarks` and `GET /summary`, each benchmark gains `source_url`, `groups`, `largest_gap_group`, `largest_gap_pp` and `share_to_move_pp`, and loses `matched_rows`, `benchmark_rows`, `scored_universe` and `universe_fell_back`. In `site_data/views/`, a published table has `engine: "published"`, a `reading` note and `sources`, and `groupings` holds only the groups its source prints. Income shares and tax rates are null where the source has none.
- **Removed:** `fiscal_model/validation/distributional_validation.py`, which held a "Tax Policy Center 2018 table" whose shares are not the center's. `scripts/distribution_tests.py` takes its place.

## 2026-12-23 — The 2017-law extension carries the amounts CBO and JCT published

Record: [`planning/lanes/REVIEW_tcja_extension_scope.md`](../planning/lanes/REVIEW_tcja_extension_scope.md). Erratum `ERR-2026-011`.

- **The error.** The extension was tuned to CBO's $4.6 trillion. That total also counts $605B of interest on the added debt, which no other score here includes, and $550B of business provisions, which the proposal does not extend. The part for each provision was typed in, and the parts missed JCT's own rows by 36% on average.
- **The fix.** The yearly path is CBO's (publication 60114, Table 2), and each part's share comes from the two totals CRS R48286 prints for it. Without the SALT cap, the calculator's own estimate of that cap is added.
- **Proposals:** full extension +$4,581.9B → **+$3,893.4B**, without the SALT cap +$6,494.5B → **+$5,049.0B**, tax rates only +$3,114.7B → **+$2,453.6B**.
- **Comparisons:** the full extension is compared with CBO's $3,423.0B for the same provisions (was $4,600B), and the version without the SALT cap with CRFB's $5,100B (was the repository's own $5,700B). Both were entered before the new method was run.
- **What counts as a test:** nine rows now carry published figures, so they report as tuned. Seven of them were checks of the calculator until now. Tuned rows go from 12 to 19, mean 1.7% → **3.5%**. Real-policy checks go from 47 to 40, mean unchanged at **35.7%**. With the seven put back they read 47 at 34.8%.
- **July 2025 law:** AMT relief and the $40,000 SALT cap are still tested, at 49.0% and 31.8%. The SALT row now runs the enacted cap instead of a flat $10,000.
- **Today's law:** the assistant's notes, the methods text and the classroom assignment say that the July 2025 law made most of these provisions permanent. Ten notes were rewritten from documents that were opened.
- **"Who pays":** the note under the two whole-law tables no longer credits a CBO table. The table it named does not exist.

## 2026-12-23 — The three Social Security cap designs share one sourced method

Record: [`planning/lanes/REVIEW_social_security_cap.md`](../planning/lanes/REVIEW_social_security_cap.md). Erratum `ERR-2026-010`.

- **The error.** Removing the taxable maximum was scored at −$3,200.0B because a yearly amount had been typed in to produce that figure, and the page credited it to the Social Security Trustees. No Trustees report prints a ten-year dollar score. The 90 percent maximum was typed in the same way from CBO's 2018 volume, rounded, and dated 2024.
- **The fix.** Both designs now read the wages that would become taxable from the Social Security Administration's wage distribution, on CBO's path for the maximum, as the $250,000 design has since lane B3. No constant is fitted to a target.
- **Proposals:** no maximum −$3,200.0B → **−$2,023.2B**, 90 percent maximum −$800.0B → **−$835.8B**.
- **Comparisons:** both rows moved to CBO's own tables, entered before the new method was run. No maximum: −$2,100.1B against CBO's −$1,893.3B (December 2026, Option 49), **10.9%** over. 90 percent maximum: −$804.1B against −$727.6B (December 2024, Option 62), **10.5%** over. Both had read 0.0%, which was arithmetic. The tuned tier goes from 14 rows to 12.
- **Build:** the published prices are now −$1,893.3B and −$727.6B, so four of the five starting packages save less.
- **Bill tracker:** a bill read as changing the maximum is held for a person to check, because the reader cannot tell that from a tax on earnings above a threshold.
- **Ask:** its Social Security note is rewritten on the 2026 Trustees Report. It had the 2025 dates and shortfall.
- **Package builder library:** `compose_and_score`, which no page calls, could fall short of a revenue floor and could hold two designs of one reform, such as two versions of the Social Security cap. It now does neither.

## 2026-12-23 — Tariff pages name the law they start from (PR #400)

Erratum `ERR-2026-009`. No score moved.

- Every tariff score is a change from 2024's tariffs, and the pages had named the February 2026 baseline as the starting point. They now name both, and say which tariffs have since been imposed, struck down or refunded.
- No starting package holds a tariff any more.

## 2026-12-23 — Each "Who pays" table adds up to its page's score

Record: [`planning/lanes/REVIEW_who_pays_tables.md`](../planning/lanes/REVIEW_who_pays_tables.md). Erratum `ERR-2026-008`. No score, validation row or published-table check moved.

- **The errors.** Fifteen of the 29 tables had them. A permanent $40,000 SALT cap showed the table for repealing the cap. Three versions of the 2017 tax law shared one table and a typed $460.0B total. Three surtaxes left out capital gains. Both child credit tables used a flat amount per child. Six pages divided the average by the returns a proposal reaches instead of by every return in the group. Nine pages printed a share of returns paying more or less that the method had not counted.
- **Two laws, named.** `fiscal_model/distribution_laws.py` says which two laws a table compares, starting from the law the score starts from. The household engine runs both.
- **The score's dollars and year.** `fiscal_model/distribution_table.py` multiplies every group by one factor, so a table adds up to the score's effect in one fiscal year before any behavioral response. `/score/views` and `site_data/views/` gained `notes`, `year_basis`, `income_year`, `scaled_to_score` and `own_total_billions`.
- **Largest moves.** Child credit extension, top fifth's share: 22.0% → **49.5%**. Social Security donut, top fifth's average: $103,757 → **$6,001**. $40,000 SALT cap, total: −$111.1B → **−$17.2B** (FY2030).
- **The household pilot** under "Other scoring models" reads the same two laws. Its ten-year figures for the three surtaxes moved (−$294.2B → −$861.0B for 5 points above $1 million), and it now covers the rates-only extension and both child credit pages.

## 2026-12-22 — An income class is divided by dollars as well as by filers

Record: [`planning/lanes/REVIEW_income_class_split.md`](../planning/lanes/REVIEW_income_class_split.md). Errata `ERR-2026-006` and `ERR-2026-007`.

- **The error.** IRS Table 1.1 prints one row for everyone between $200,000 and $500,000. The part of that class above $400,000 was given a third of its returns and a third of its income, so those filers were scored at about $288,000, below the threshold they were selected for. A 2.6-point rise above $400,000 therefore raised less than the same rise above $500,000.
- **The fix.** `fiscal_model/data/class_density.py` fits a bounded Pareto curve to each class's own filers and dollars and reads both shares off it. There is no new constant, and thresholds that are IRS class boundaries do not move.
- **Presets:** 39.6% top rate −$231.4B → **−$418.1B**, Medicare surcharge −$336.4B → **−$505.6B**, 45% top rate −$881.9B → **−$979.7B**. Tailor and Ask move the same way for any threshold inside a class. The behavioral offset at $400,000 falls from 35% to 24% of the static score, because it was computed from the same undercounted incomes.
- **Treasury's 39.6% proposal is priced on the law Treasury scored it against** (`biden_high_income_tax.v3`). Under that law the 39.6% rate came back by itself in 2026, so the old row charged 2.6 points on top-bracket income in nine years when the proposal changed nothing there. The row goes from 1.3% to **38.8%** under: the 1.3% was two errors cancelling.
- **Option checks:** 44 rows, mean 10.5% → **11.5%**, within 25% 41 → **40**. Ordinary rate changes 9.0% → **12.6%**, and the owner raised that class's CI ceiling from 12 to **16**. The other ten rows of the class went from 9.8% to 10.0%.
- **Wording:** six pages said a typed threshold was fixed in dollars. It is read in the dollars of the latest IRS year and rises with incomes. No score changed for this.

## 2026-09-29 — The API and Ask report the app's dynamic view (`4726e68`)

The owner chose to route rather than wait for the `EconomicModel` lane. Record: `planning/ROUTE_TO_9.md`, "Status, 2026-09-29".

- **One dynamic computation.** `fiscal_model/dynamic_view.py` is the app's dynamic view with no UI attached, and the app, `POST /score` and `/score/preset`, Ask's scored hypotheticals and the Ask page's context all call it. The engine runs conventionally for the API and Ask, so `EconomicModel` is never consulted.
- **API contract change, dynamic requests only.** `ten_year_deficit_impact` is the conventional score in every mode. `dynamic_adjusted_impact` = conventional − `revenue_feedback` + `debt_service`. New: `debt_service`, `dynamic_model`, and per-year `debt_service` and `dynamic_effect`. A macro failure nulls the dynamic fields with an `error_message`. +2.6pp above $400K: −$86.1B → −$338.9B, the app's figure. All 53 presets' dynamic answers moved; no static response did, beyond the new null fields.
- **In-app:** the Scoring Methods tab's "FRB/US-Lite" column, the side-by-side totals, the state tab, the SALT and AGI-column captions, the cumulative chart's band and the CSV's Low/High and GDP columns no longer read `EconomicModel` on a dynamic run. The tariff caption no longer says a dynamic headline applies feedback, and the Methodology page's dynamic-scoring notes describe FRB/US-Lite rather than printing `EconomicModel`'s multiplier table (`4461459`).
- **Fixed:** Ask's spending hypotheticals, which had never constructed.
- **Unchanged:** the app's own dynamic figures (byte-identical, 45 presets × both models), every validation output, and `EconomicModel`, whose supply-channel weighting remains a pre-registered lane.

## 2026-09-29 — ROUTE_TO_9 first fixes: package uncertainty, key redaction, generated evidence

No scored number moved: `cold_holdout.py --json` and `run_validation_dashboard.py` are byte-identical before and after. Record: `planning/ROUTE_TO_9.md`, "Status, 2026-09-29".

- **Package uncertainty is order-free.** `score_package` applied the first policy's factor to the net total, so reversing a tax rise and a spending rise changed the band 1.5× at the same −$1,038.83B. A package's band is now the sum of its components' bands.
- **Bounds are ordered for savings.** The spread multiplied the signed estimate, so every deficit-reducing estimate had `low` above `high` — including `/score/tariff`, which returned `low > central > high` for every tariff. The wider side is now always the higher-deficit side, as `ASYMMETRY_HIGH` documents.
- **API keys are never logged.** An unlabelled or empty-label `FISCAL_API_KEYS` entry is logged as `unlabelled-key-<n>` instead of as the secret.
- **One generated report for the figures every surface quotes.** `scripts/build_current_evidence.py` writes `data_files/validation/current_evidence.json`; About, Methodology and the Ask assistant read it, and `tests/test_current_evidence.py` recomputes it and pins the docs' live headline sentences to it. Ask now quotes a policy's own class error, and its corporate path names its real benchmark.
- **`/score` reports its baseline vintage** ("February 2026") instead of "unknown".
- **Docs synced** to the live tier (44 @ 15.2%, 36 within 25%, gates 20/35 and corporate 51), two dead documented commands fixed, the README catalog and IRS vintage corrected, CONTRIBUTING's blocking steps completed, and `planning/ROADMAP.md` rewritten as an index naming ROUTE_TO_9 as the active plan.
- **Recorded, not fixed:** `EconomicModel`'s unweighted supply channel makes the API's dynamic score of +2.6pp above $400K −$86.1B where the app's is −$338.9B. An owner decision — taken the same day; see the entry above.

## 2026-09-13 — Corporate Outlook vintages (PR #173, diagnosed in #172)

- `cbo_corporate_receipts.csv` carries the April 2018, September 2020 and May 2022 Outlook corporate receipts paths; each CBO Options corporate row reads the edition it was priced on.
- Out-of-sample corporate +1pp rows: 99.7% → 53.4%, 93.1% → 21.8%, 49.2% → 41.6%, 2024 row byte-identical; class 71.6% → 40.3%; Tier 1 18.0% → 15.2% on the same 44 rows. No preset moved.
- Gates re-derived by rule: pooled 25/34 → 20/35, corporate class 90 → 51.
- PRs #171 (public headlines synced to the 44-row tier) and #172 (the diagnosis memo and check-only script) landed the day before.

## 2026-09-11 — Lane R3: the Tier 1 battery grows 22 → 44 (PR #169)

- 22 pre-registered out-of-sample rows from CBO's 2018, 2020 and 2022 *Options for Reducing the Deficit* volumes, each scored on its own decade; every existing row byte-identical; calibrated tiers and leave-one-out unchanged.
- Tier 1 reads 44 @ 18.0% / 12.3% median, 26 within 15%, 35 within 25%; seven of eight classes now n ≥ 3.
- CI gates re-derived upward on the grown battery by the workflow's own rule: pooled 15/19 → 25/34; capital gains and tax expenditure ceilings tightened.
- `CBOScore.assistant_anchor_eligible` keeps pre-2025-vintage corporate rows out of the Ask assistant's interpolation anchors.

## 2026 — ongoing

### Wave F — the corporate default moves to `derived`, the Section 232 base is read at HS-10, and CBO's statutory rate table turns out to exist (2026-09-11)

Four PRs: three modelling lanes of
[`planning/ROUTE_TO_8_5.md`](../planning/ROUTE_TO_8_5.md) — **#164** R8 tariffs
from CBO's own tariff model, **#166** R5/H3b the corporate mechanism, **#165** R4
the statutory parameter schedule — plus **#167**, a provenance-pin fix on R1's
baseline transcription. Records in [`planning/lanes/`](../planning/lanes/).

**Two of the three lanes registered their movement as a regression before taking
it, and the third refused its own headline mechanism on the merits.** Every
pre-registered figure landed; R8's five scores landed **to the cent** against a
reimplementation that does not import `fiscal_model`.

| Tier | Before (post-Wave-E) | After (merged) |
|---|---|---|
| Out-of-sample, pre-registered | 22 @ 11.6% / 8.9% median / 18 within 15 / 19 within 25 | **22 @ 11.8% / 8.9% / 17 / 19** |
| … error mass | 255.3 | **258.9** |
| … rows that moved | — | **1** (`cbo_opt45_top4_brackets_2pp`, 14.3% → **17.9%**) |
| Calibrated, fitted | 15 @ 1.6%, 15/15 | **15 @ 1.6%, 15/15** |
| … held in place | 26 @ 12.4% / 2.4% | **26 @ 12.4% / 2.6%** |
| Unfitted reconstructions, scored | 38 @ 37.5% / 30.1%, 11 within 15 | **38 @ 42.3% / 30.1%, 11 within 15** |
| … **with the retired rows held in place** | 40 @ 55.5% / 33.6% | **40 @ 60.0% / 33.3%** |
| … `Trade` sub-population | 5 @ 43.6% | **5 @ 80.5%** |
| … `Corporate` sub-population | 2 @ 92.3% | **2 @ 90.1%** |
| Leave-one-out | 18 @ 36.5% / 30.2% | **byte-identical** |
| Published targets | 73 of 77 | **73 of 77** |
| Tier 1 CI gate | `15 / 19` | **`15 / 19`** (re-derived; every threshold re-derives to itself or would loosen) |
| Full suite | 4,136 passed / 7 skipped | **4,238 passed / 7 skipped** (4,239 with the docs-sync PR's gate test) |

**The reconstruction tier's 4.8pp is accuracy on a constant population** — the
same 38 rows either side — and **three quarters of it is one row against a target
nobody published**: `steel_tariff_25` 75.3% → **258.1%**. On the four trade rows
that *have* a document the block moves **35.66% → 36.16%**, which is the figure to
quote.

**#166 — `CORPORATE_APP_MODE` is now `derived`.** Owner decision ⑤ was executed on
a rule fixed *before* the lane implemented anything: **both** metrics had to
favour `derived`, with no tie-break and no re-weighting. Both did — mean error
over the three published corporate targets, **61.43% against 62.75%**, and the
+7pp estimator-span position, **inside** the four-house span (−$1,349.9B to
−$935.8B) against **$47.27B outside and larger than all four**. Three
qualifications ship in the module docstring beside it: `derived` **wins the mean
while losing two rows of three** (the row it wins is the only one whose *scope*
matches what the factory builds); **neither mean is small**; and **nothing was
retuned**, the fitted constant reading 1900.0 either side. The lane's own headline
mechanism — CBO's published loss-firm haircut — was **sourced and refused on the
merits**, because it adjusts a *statutory rate* inside a user-cost expression
while this module multiplies a base that is CBO receipts ÷ that rate, and CBO
itself divides the factor back out where the other input carries it, *"to avoid
double-counting"*. `cbo_opt64_corporate_rate_1pp` is therefore **unmoved at
44.5%**, three pre-registered bands are reported as missed, and the lane's
hand-off is that this row's remedy is spent: what the class needs is a **second
out-of-sample case**, not another mechanism.

- 🏢 **Biden Corporate 28%** −$1,397.21B → **−$1,310.92B** (static), −$736.71B →
  **−$662.55B** (dynamic)
- 🏢 **Trump Corporate 15%** +$1,491.76B → **+$1,562.75B** (static), +$885.79B →
  **+$949.20B** (dynamic)

Both carry a Decision 6 caption computed from the scored result; neither badge
moved. Both also acquired a declared `runner_shape` divergence at 1.42% and
1.13%, and the decomposition is **100% window and 0% policy build** — because
`reported` prices a rate change against a fitted aggregate the engine grows from
the policy's own start year, so a window shift cancels exactly, while `derived`
reads a fiscal-year-indexed path and genuinely answers a different decade
differently ($18.30B). *That property is the right behaviour and only the flip
revealed it.*

**#164 — the tariff offset is JCT's own year path and the Section 232 base is
read at HS-10.** The offset goes from a round `0.25` cited secondhand to JCT's
published **0.244 (2025) → 0.241 (2035)**, read as the window mean over the
policy's own years; it enters a year-blind engine call *exactly*, because the
tariff gross is flat and `Σ_t g(1−o_t) = n·g·(1−ō)` is an identity a test asserts.
The bases move to CBO's own annex lists: steel **$108.4B → $219.4B**, autos
**$198.5B → $555.0B**. **The declared bracket was wrong at both ends, which is the
lane's headline finding** — 558 of the 1,180 *primary* article lines are in HS-73,
which the "floor" excluded, while the derivative annex lives in chapters 82–95,
which HS-73 does not contain at all; the measured base is **2.04× what had been
called a ceiling**, and *a bracket built from the wrong dimension is not
conservative in either direction*. The auto carve-out was **4.5× too large** and
the repository's own source note had said so for a wave. CTAM's Boehm column is
**refused on the merits** — it is a time shape on a CES nest, not an
import-demand elasticity.

- 🏭 **25% Steel/Aluminum Tariff** −$105.17B → **−$214.94B**
- 🏭 **25% Auto Tariff** −$203.90B → **−$576.56B**
- 🏭 **Trump Universal 10% Tariff** −$1,369.83B → **−$1,380.97B**
- 🏭 **Trump 60% China Tariff** −$331.12B → **−$333.81B**
- 🏭 **Reciprocal Tariffs** −$1,641.98B → **−$1,655.34B** (still **inside** its
  published range, distance $0.0B)

All five carry a Decision 6 caption; it now prints the offset to one decimal
(**24.4%**, the policy's own window) and, for the two Section 232 presets, names
the base.

**#165 — CBO's statutory rate table exists, and reading it makes one row worse.**
`cbo_opt45_top4_brackets_2pp`'s own limitation said a published post-2025 rate
table "does not exist"; CBO publication 53724 is 130–150 variables × CY2021–2036
across three vintages, now transcribed (**5,531 rows**, SHA-256 pinned) and
carrying the 2026 revert in full — **which is not a uniform shift**, joint floors
falling 3.5% while head-of-household floors rise **65.5%**, so a scalar threshold
cannot express it and neither can a scalar plus one joint amount.
`Policy.scores_by_year()` ships with two implementers, and
`TaxPolicy.threshold_indexation` names an assumption nobody could read off the
code (`"income"` default / `"statutory"` / `"nominal"`). The row goes **14.3% →
17.9%**, and **the plan's stated direction for it was backwards** — corrected in
place with attribution. **The arithmetically wrong variant scores four times
better (3.61% against 17.86%) and is written into the row's `known_limitations`
rather than taken.** **Zero presets, zero Tailor rows, both calibrated tiers and
the donor matrix are byte-identical.**

**#167 — all six CBO baseline SHA-256 pins were a CRLF checkout.** Every recorded
digest was the digest of a Windows `git clone` working tree under
`core.autocrlf`, and not one was the digest of anything the pinned URL could
serve; each reproduces exactly by rewriting the served bytes LF → CRLF, verified
three ways. **The defect stayed invisible because the only path that ever
recomputed a digest read that same converted clone** — *a pin that can only be
verified against the machine that minted it is not a pin*. Beyond new values,
`DIGESTS` is a constant reads are never assigned back into, an unpinned key is
refused before anything is read, a mismatch **names its cause**, `--check`
refuses `--source-dir`, and a new `--offline-check` replays the whole
transcription from verbatim vendored copies. Both data CSVs are byte-identical at
the working-tree *and* blob level; **no scored number moved.**

**CI gates re-derived and none moved.** By the workflow's own rule, downward only:
the pooled ceiling is `ceil(11.8 × 1.25) = 15 →` nearest 5 `= 15`, re-deriving to
itself, and the floor `19 − 1 = 18` would **loosen** a gate the battery meets with
no slack, so it stays at **19**. Per class, `ordinary_rate_change` now derives to
`ceil(13.85 × 1.25) = 18` and is **held at 15** — tighter than its own
re-derivation for the second wave running — while the other seven re-derive to
themselves.

### Wave D and the first Wave E lanes — a baseline read off CBO's own tables, four targets withdrawn for want of a document, and two magnitudes that finally have one (2026-09-11)

Ten PRs: three Wave D lanes of
[`planning/HIGH_STAKES_ACCURACY.md`](../planning/HIGH_STAKES_ACCURACY.md) —
**#155** PTC coverage composition (H11), **#157** expenditure offset magnitudes
(H7), **#158** the illustrative preset group (H12); the two owner-decision lanes
its §4 had left open — **#160** decisions ③ and ④, **#161** the SALT current-law
baseline (decision ⑧); and the first two lanes of
[`planning/ROUTE_TO_8_5.md`](../planning/ROUTE_TO_8_5.md) — **#162** R2, Tier 1's
secondhand targets, and **#159** R1, the baseline transcription. Plus **#153** and
**#154**, the CBO GitHub survey memos that made R1 possible, and **#156**, the
roadmap itself. Records in [`planning/lanes/`](../planning/lanes/).

**This is the wave that made the out-of-sample battery smaller, and every
document here says so before it quotes the mean.** Four rows were withdrawn
because their targets are in no publication — never because of the size of their
error — so 26 @ 14.5% → 22 @ 11.6% is mostly a change of denominator. The
**share** within 25% rose 84.6% → 86.4% while the **count** fell 22 → 19, and only
one of those two is comparable across a battery that changes size.

| Tier | Before (post-Wave-C) | After (merged) |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 14.5% / 11.5% median / 16 within 15 / 22 within 25 | **22 @ 11.6% / 8.9% / 18 / 19** |
| … error mass | 376.1 | **255.3** |
| … `secondhand` targets | 5 | **0** — every row is now a `line_item` |
| Calibrated, fitted | 16 @ 1.5%, 16/16 | **15 @ 1.6%, 15/15** (`cap_charitable` reclassified) |
| … held in place | 27 @ 11.9%, 22/27 | **26 @ 12.4% / 2.4%, 21/26** |
| Unfitted reconstructions, scored | 39 @ 56.7% / 36.9%, 10 within 15 | **38 @ 37.5% / 30.1%, 11 within 15** |
| … **with the retired rows held in place** | — | **40 @ 55.5% / 33.6%, 11 within 15** |
| … retired targets | 0 | **2 @ 397.2%** at withdrawal |
| Leave-one-out | 18 @ 35.7% / 29.1%, 6 within 15 | **18 @ 36.5% / 30.2%, 5 within 15** |
| Published targets | 77 of 81 | **73 of 77** |
| Tier 1 CI gate | `20 / 22` | **`15 / 19`** |

**Never quote the reconstruction tier's 37.5% on its own line.** Withdrawing a
93.3% row and a 701.0% row from a tier averaging 56.5% over 39 buys **18 points of
"improvement" for nothing**, so `run_validation_dashboard.py` prints the same tier
with both rows folded back at the error they carried on the day they were
withdrawn — **55.5% over 40** — on the line beneath. Quoting the smaller figure
requires skipping a line, which is the point of printing it that way.

**#159 — the baseline is CBO's own table.** `CBOBaseline` stopped reconstructing
each vintage's levels from eleven `GDP_RATIOS` applied to FRED's latest nominal
GDP plus hand-entered growth rates, and now reads CBO's published tables,
transcribed from `US-CBO/cbo-data` @ `284a9566`, pinned by commit and verified by
SHA-256 per file. `cbo.gov` returns HTTP 403 to this environment;
`github.com/US-CBO` does not, and publishes the same tables as CSV under a
public-domain dedication. The February 2026 ten-year deficit went **$29,529.1B →
$23,143.30B** against CBO's printed $23,143.3B, end-of-window debt/GDP **103.8% →
118.0%**, and January 2025 **$27,710.6B → $21,758.3B**. `VINTAGE_SOURCING` is now
computed **per line**, because all three vintages had been graded `sourced` and
the grade was false for two: February 2026's ten-year Treasury note *fell* 4.5% →
3.9% where CBO's own table *rises* 4.10% → 4.38%, and
`real_gdp_growth + inflation` is not nominal GDP growth — the reconstruction added
a real rate to a *PCE* index. Eleven out-of-sample rows moved, in **both**
directions, because the defect was a growth rate rather than a level: CBO's own
FY2023 → FY2025 nominal growth is **10.70%** where the block assumed **8.99%**.
The two CBO Option 46 rows went **49.8% → 7.9%** and **37.4% → 2.4%**, while
`biden_high_income_tax` went **9.2% → 21.9%** — a row that improves when the base
is wrong is a row that was cancelling two errors. An eleventh row moved through a
channel nobody had listed: `cbo_opt56` **13.1% → 12.8%**, through a baseline
*assumption* rather than a level. **February 2024 keeps a reconstructed budget
path** (CBO publishes no `ten_year_budget` file for that edition; June 2024 is
publication 60039, a different document), so **its debt/GDP is a mixture and must
not be quoted**. The default February 2026 vintage is publication **61882**, *The
Budget and Economic Outlook: 2026 to 2036*, through CBO's 51118 data release; it
reproduces that report's own headlines (FY2026 −$1,852.7B, FY2027–2036
−$24,406.0B, FY2036 −$3,115.4B), and the app's $23,143.3B is the same table over
the app's own FY2026–2035 window — **CBO's headline ten-year window is
FY2027–2036**, so the two are different decades of one table. Eight generic
presets moved **+2.97%** static and two corporate presets dynamic-only, against a
registered prediction of zero — the first sweep had scored dicts rather than
policies and recorded 106 identical errors, which is PR #119 §7.5 in a second
costume: **a sweep must fail loudly on a row it could not score.**

**#162 — Tier 1's last five unsourced targets.** Nineteen percent of the battery
carried **33.4% of its error mass**, and it was the 19% whose targets nobody could
open. `illustrative_1pp_all` was **superseded** onto CBO publication 58164's
Option 13 alternative 1, **−$1,081.3B** over FY2023–2032 (report p. 72, "Data
source: Staff of the Joint Committee on Taxation" — which matches the old target's
claimed attribution), taking the row **24.5% → 14.3%** on the merged tree. Four
were **retired with the search recorded**: the Warren ultra-millionaire surtax
(TPC's *AGI Surtax Options* simulation is thirteen tables and every one is a **10
percent** surtax — and the row's *name* is wrong, since Warren's Ultra-Millionaire
Tax Act is a **wealth tax on net worth**), the Medicare surcharge, the 5pp top
rate above $1M, and the 2pp cut above $500K. **The Medicare surcharge proves the
rule rather than bending to it**: Treasury's FY2025 Green Book prints the proposal
at **1.2 percentage points** and **$403,790M**, and the model's −$408.6B sits
**1.2% from it** — but the row applies 2pp, so restated on the document's own rate
it reads **39.3% under**, worse than the 31.8% it had been reporting. **A
retirement that raises the honest error is the cleanest demonstration that the
rule is about documents and not about means.** Two costs are recorded rather than
absorbed: the withdrawn cut was the battery's only rate cut and only positive
target, and the AGI-inclusive class is down to n=2.

**#160 — owner decisions ③ and ④.** `iija_2021_discretionary.v3` scores the bill
on **FY2022–2031**, the ten fiscal years CBO's own estimate covers; the target is
unchanged at +$415.448B and only the shape input moves, taking the row **18.2% →
0.28%**. Read that as **two terms nearly cancelling**: the path outlays $434.1B,
4.5% high, while $19.8B falls outside even this window. And the two pharma
`model_estimate` targets were **retired — the ledger's first retirements**:
`expand_drug_negotiation`'s −$500B was this repository's own extrapolation from a
figure that was never a negotiation score but CBO's total for a whole title, and
`international_reference_pricing`'s −$100B was derived from a **RAND price
index**, which is a price statistic and not a budget score. The reconstruction
tier's `model_estimate` target count went **2 → 0**.

**#161 — a SALT cap path from the statute.** `SaltCapBaseline` carries three named
cap paths transcribed from IRC §164(b)(6)–(7) as amended by **P.L. 119-21
sec. 70120** — $40,000 in 2025 indexed at the statute's own 101 percent, reverting
to **$10,000 in 2030**, with a 30-percent-of-excess phasedown above $500,000 — so
the app scores current law while each benchmark scores the baseline its own
document was measured on. **Both validation rows are unchanged**; the shipped
preset moved **+$1,155.6B → +$740.3B**, because the old figure repealed a cap
current law does not impose until 2030. An independent check the repository
already held: JCX-35-25 line 20 scores sec. 70120 at **+$946,209M**, and the new
mechanism returns **$723.1B, −23.6%** against it.

**#157 — two offset magnitudes that now have a document.** Mortgage repeal
**0.10 → 0.14502762**, which is `1 − 61.9/72.4` from Poterba & Sinai (NBER WP
14253); the charitable benefit-rate ceiling **0.40 → 0.22077987**, from CRS
R40518's central price elasticity of **ε = 0.5** converted through the module's own
identity, because a price elasticity and a share of a revenue effect are different
quantities. The shipped 0.40 **inverts to ε = 0.906, above CRS's own published
high of 0.79**. Both moving rows were **pre-registered regressions**:
`cap_charitable` 0.3% → 12.5% and `eliminate_mortgage` 26.5% → 30.2%, with the
leave-one-out suite 35.7% → 36.5%. A **fifth** mechanism for leaving the fitted
tier turned up with it — `cap_charitable`'s 12.5 annual had been fitted so
`static × (1 + 0.40)` lands on −$200.0B, so sourcing 0.40 leaves the constant
fitted to a quantity the module no longer computes. Three magnitudes remain
unsourced with their searches recorded.

**#155 — the PTC offset is a composition, not a ratio.** A four-channel engine
priced per coverage person-year from CBO/JCT publication 60437 replaces a single
transferred **19.28%**, giving a window share of **12.32%** and taking
`repeal_ptc` **29.6% → 23.6%**. The aggregate had been booking CBO's **+$21B of
Medicaid and CHIP as a cost rather than a saving** — $31.39B in the wrong
direction — and its denominator was an *extension's* marginal enrollee at
**$5,370/yr** where a *repeal* removes the average subsidized enrollee at
**$8,671/yr**. The correction that would have flattered the row was declared and
declined.

**#158 — five presets demoted, zero numbers moved.** The pharma and
double-enforcement presets sit under **`Illustrative - unfitted reconstructions`**
on Explore and Build, last in order, with each preset's live error. Nothing left
any registry, so every link still scores, and every scored artifact is
byte-identical. Two findings: demoting a whole group **deleted** Explore's `Drug
Pricing` area rather than emptying it; and the values composer, which is the real
default package, selects `irs-enforcement-double` into **all five** archetypes.

**Presets that moved:** 13 of 53 — `salt-cap-repeal` **+$1,155.6B → +$740.3B**,
`charitable-deduction-cap` **−$200.6B → −$174.9B**, `aca-ptc-repeal` **−$774.1B →
−$840.8B**, eight generic presets **+2.97%** static, and two corporate presets in
dynamic mode only. The other 40 score to the cent in both engine modes.

### Wave C — a band from the policy's own class, a headcount that matched the module's other death rate, and retaliation out of a conventional score (2026-09-11)

Four PRs, the third wave of
[`planning/HIGH_STAKES_ACCURACY.md`](../planning/HIGH_STAKES_ACCURACY.md):
**#149** empirical accuracy bands (H4), **#151** the decedent headcount (H5),
**#150** tariffs (H8), and **#148** the preset label figures that discharged
§6.2 item 43. Records in [`planning/lanes/`](../planning/lanes/) —
`HSC_h4_empirical_bands.md`, `HSC_h5_decedent_headcount.md`,
`HSC_h8_tariff_feedback.md`, `HSC_label_figures.md` — and §5.9 of
[`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md).

**This wave is the mirror image of Waves A/B.** No target moved and no constant
was retuned, so the fitted tier, its held-in-place reading, leave-one-out and all
81 provenance fields are byte-identical. The two tiers that moved both moved on
**mechanism**, and they moved in opposite directions.

| Tier | Before (post-Wave-B) | After (merged) |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 14.7% / 12.6% median / 15 within 15 / 23 within 25 | **26 @ 14.5% / 11.5% / 16 / 22** |
| … error mass | 383.3 | **376.1** |
| Calibrated, fitted | 16 @ 1.5%, 16/16 | **unchanged** |
| … held in place | 27 @ 11.9%, 22/27 | **unchanged** |
| Unfitted reconstructions | 39 @ 55.5% / 29.9%, 11 within 15 | **39 @ 56.7% / 36.9%, 10 within 15** |
| … *the same 39 rows* | 55.5% | **56.7% — accuracy, not composition** |
| … `Trade` sub-population | 5 @ 34.2% | **5 @ 43.6%** (35.66% on the four with a document) |
| Leave-one-out | 18 @ 35.7% / 29.1% | **unchanged, donor matrix byte-identical** |
| Preset badges | 44 | **unchanged** |
| Tier 1 CI gate | `20 / 22` + eight class ceilings | **`20 / 22`**, capital gains **26 → 24** |

**#151 — the decedent headcount.** `CapitalGainsBaseline._decedent_template`
divided households by `estate_flow_rate` — Poterba & Weisbenner's **dollar** flow
of estates over net worth — to get a headcount of **408,532** against roughly
3.09 million NCHS deaths, while the same module has priced the lock-in wedge and
the accrued-gains drift off `death_exit_rate()`'s **2.647%/yr** since Wave 2.
**One module, two death rates 8.3× apart.** The count is now **3,384,194**; the
$196.2097B level is untouched, so gains at death by group are identical to twelve
significant figures and the count enters only as a divisor. A fixed per-donor
exclusion therefore bites 8.3× harder: `cbo_opt51_gains_at_death` **20.3% →
35.5%** (a registered regression), `biden_capital_gains_39` **32.8% → 27.0%**,
`treasury_capgains…v2` **18.4% → 1.8%**, `cbo_opt47` unmoved to the cent; the
capital-gains class **20.5% → 18.7%**. **The 1.8% is not accuracy**: the count and
the level come from the same ratio, only the count was authorised to move, and the
level that flow implies is **7.1×** below the module's own death-exit rate.
**The plan's "apply the rate by size class" was refuted in sign** — the wealthy
are older, so a size-graded rate is *higher* at the top (2.8400% against 2.6468%)
and takes the implied top count to 38,908 where the uniform swap takes it to
36,262, both further from SOI's 7,194. No preset moved; three Tailor shapes did,
by 19–31%.

**#150 — tariffs, where the plan's residual cause was backwards.** All five
targets are *conventional* estimates and the model sat **below** every one, so
adding the GDP-feedback drag the plan prescribed would have moved every row
further out; the 0.60–0.66 vs 40–50% net/gross comparison was a **denominator
mismatch** besides (on the knowledge snapshot's own denominator the universal
preset already read 0.589). The channel is built and **reported beside** the
score, the column structure Tax Foundation FF861 publishes. What moved the rows is
that **retaliation left the conventional score** — a category error against every
target the scorecard carries, and one the repository's own knowledge file had
already described correctly while all five scenarios and presets ran the other
way. `estimate_behavioral_offset` is now **0.7125 of gross** in either direction
against FF861's implied 0.738. `trump_universal_10` **42.03% → 36.91%**,
`trump_china_60` **57.17% → 49.06%**, `auto_tariff_25` **52.81% → 47.20%**,
`reciprocal_tariffs` **6.88% → 9.47%** (and `within_published_range` **False →
True**, distance $3.2B → $0.0B — both readings are correct and the row carries
both), `steel_tariff_25` **11.89% → 75.28%**, registered. Two cheap fixes landed
too: `reciprocal_coverage_rate = 0.50` is **deleted** for EO 14257's own
bilateral-deficit formula on Census 2024 across 230 partners, reproducing **all
sixteen published Annex I rates within 0.80pp**; and the steel base reaches the
Section 232 derivative chapter, $58.9B → $108.4B — **1.84×, not the "roughly
triple" this repository stated in three places** — declared an upper bound. Five
shipped presets moved with a Decision 6 caption: Trump Universal 10%
**−$1,258.5B → −$1,369.8B**, Trump 60% China **−$278.4B → −$331.1B**, 25% Auto
**−$182.2B → −$203.9B**, 25% Steel/Aluminum **−$52.9B → −$105.2B**, Reciprocal
**−$1,396.8B → −$1,642.0B**. The other 44 score to the cent in both modes.

**#149 — accuracy bands from the policy's own class.** Zero scored numbers move
and every headline caption changes. The band is now the observed Tier 1 error
spread of the policy's **own class** — inner half-width the class mean, outer the
class's worst row — keyed by the same routing the CI per-class gate uses
(`fiscal_model/validation/policy_classes.py`, which `cold_holdout.py` now imports
and is byte-identical). **26/26 Tier 1 rows fall inside their class's outer
band**, and inner coverage is *computed and printed*, not asserted: it is not a
majority everywhere — `ordinary rate change` covers 1 of 4. **The largest defect
it removes was not on the plan's list**: `get_band_for_result` fell through to
`Generic`, which **is** the Tier 1 tier, so **31 of 56 surfaces printed "±14.7%
across 26 calibrated runs"** for policies with no Tier 1 row — *International
Reference Pricing* drawing a ±14.7% ribbon beside a scorecard row 701.0% from its
target. The two replaced branches were both fixed proportions of the point
estimate. **18 of 53 presets get a band; 35 print no band and say why**, with
their own row's error and tier beside the absence.

**#148 — six labels onto their row's live target, and one that was quoting the
model.** Zero numbers move. `💰 SS Donut Hole $250K (-$2.7T)` → **`(-$1.43T)`**,
`🏠 Eliminate Estate Tax ($350B)` → **`($407B)`**, `📋 Eliminate Mortgage
Deduction (-$300B)` → **`(-$368B)`**, `🏭 Trump 60% China Tariff (-$500B)` →
**`(-$650B)`**, `🌱 Repeal IRA Clean Energy Credits ($783B)` → **`(-$851B)`**,
`🌱 Repeal EV Credits ($182B)` → **`(-$182B)`**. The fifth of those **was not
quoting a target at all** — −783.0 is `model_10yr_billions`, so the app printed
its own output, positively signed, in the slot a published score occupies: the
third mechanism for a class of defect PRs #119 and #122 each found once.
`_LABELS_QUOTING_A_SUPERSEDED_FIGURE` **5 → 0**, and the label invariant now runs
against **all 40** figure-carrying labels with no exemptions. The worst stale
string was **not a label** but `assistant/knowledge/ssa_trustees_2025.md`, which
told the Ask assistant the donut was "scored by CBO at −$2.7T (model: −$2.4T,
error 12%)" — three errors in one BM25-indexed clause.

**The CI gate, re-derived by the workflow's own rule and downward only.** Pooled
ceiling `ceil(14.5 × 1.25) = 19 →` nearest 5 `= 20`, unchanged. The floor derives
to `22 − 1 = 21`, which would **loosen** the 22 Waves A/B set, so it **stays at
22** — a rule that tightens on improvement and loosens on regression is not a
gate. Per class, exactly one ceiling moved: **capital gains 26 → 24**.

**Carry-overs opened:** §6.2 items **55–65** — the *level* half of the
capital-gains death channel (the 7.1× factor, pointing the other way from #151),
twelve Build-package totals that no longer equal their member sums, two
`official_source` fields contradicting their own ledger row, a symmetric band over
asymmetric errors, 35 presets with no measured out-of-sample accuracy, a stale
"~5% / ~8%" pair in `about.py` and the assistant's system prompt, the decedent
universe, `FRBUSAdapterLite`'s crowding-out sign inverting for revenue-raisers,
`score_policy(dynamic=True)` reading `EconomicModel` rather than the tariff
impulse, the HS-10 Section 232 annex, and `steel_tariff_25`'s untraceable target.

### Waves A and B — one base rule, the base's own decade, and five targets that found their documents (2026-09-10)

Seven PRs, the first two waves of
[`planning/HIGH_STAKES_ACCURACY.md`](../planning/HIGH_STAKES_ACCURACY.md), which
re-ranks the modelling work by **who reads the number** rather than by error
mass. Wave A: **#142** one base rule across four surfaces, **#140** badges and
tiers, **#141** the two OCACT payroll targets. Wave B: **#144** base growth,
**#146** the AGI column, **#143** the corporate estimator range, **#145**
provenance. Records in
[`planning/lanes/`](../planning/lanes/) — `HSA_h1_base_rule.md`,
`HSA_h6_no_headline_without_row.md`, `HSA_h13_payroll_targets.md`,
`HSB_h2_base_growth.md`, `HSB_h2b_agi_column.md`, `HSB_h3a_corporate_range.md`,
`HSB_h9_provenance.md` — and §5.8 of
[`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md).

**Three different things moved and they must not be run together.** Tier 1 moved
on **mechanism**; both calibrated tiers and leave-one-out moved on **targets**,
with not one derivation changing; badges and provenance moved on **coverage**.
Only the first is a statement about the model.

| Tier | Before (post-Wave-7) | After (merged) |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 15.0% / 10.6% median / 17 within 15 / 22 within 25 | **26 @ 14.7% / 12.6% / 15 / 23** |
| Calibrated, fitted | 21 @ 1.73%, 21/21 within 15 | **16 @ 1.51%, 16/16** |
| … held in place (ledger rows folded back) | 27 @ 5.6%, 25/27 | **27 @ 11.9%, 22/27** |
| Unfitted reconstructions | 34 @ 57.88% / 34.2% | **39 @ 55.46% / 29.9%** |
| … *the same 34, on the new targets* | 57.88% | **58.26%** |
| Leave-one-out | 18 @ 30.1% / 19.1% | **18 @ 35.7% / 29.1%** |
| Published targets | 75 of 81 | **77 of 81** |
| Preset badges | 24 | **44** (16 fitted / 25 reconstruction / 3 out-of-sample) |
| Tier 1 CI gate | `20 / 21` | **`20 / 22`** + a per-class floor |

**#142 — one base rule.** `ordinary_income_base` had three different defaults, so
a 2pp surtax above \$400,000 scored **−\$166.5B on Tailor and −\$314.6B on Ask**,
on the same commit, with the scorecard validating only the second. One shared
default now serves all four constructors, with a grep gate against re-acquiring a
literal. Three surtax presets declare `agi_inclusive_base` and move onto the base
their sources state. **Zero validation rows moved.** Two findings nobody asked
for: 36 of the 52 presets carry the attribute and **none of them reads it**, and
`DistributionalEngine` ignores it, so one policy object yields a revenue score
and a who-pays table **2.57× apart** (a test now asserts the divergence exists).

**#140 — no headline without a row.** Badges **24 → 44**: the badged set is now
exactly the set of presets carrying an official figure, and each badge names its
**tier** rather than rating a fitted 0.0% and a 701% reconstruction in one
vocabulary. **Six presets now carry a badge saying they are more than 50% from
their published target, and five said nothing at all before.** The map is keyed
by stable preset id, which is what let five renames and five superseded figures
land without losing entries. `get_confidence_context` has **no caller in the
tree** — a live defect on a dead function, fixed so wiring it later is safe and
reported as such.

**#141 — the two OCACT payroll targets.** No model change, zero numbers moved.
OCACT scores E2.1 and E2.5 as **+2.55% and +2.50% of taxable payroll** and
publishes **no ten-year dollar amount at any horizon** — verified three ways,
including that "billion" and "trillion" do not appear once across the whole
category summary. −\$2.7T traces to a Peter G. Peterson Foundation sentence about
a *benefit-crediting* variant; **−\$3.2T matches nothing either body prints**.
Unpredicted: both published paths **ramp** (\$122.0B → \$192.0B) and the module
stamps a flat \$270B.

**#144 — grow the generic base on the scored vintage, and the tier mean rose.**
Every generic run had returned the same tax-year-2023 annual ten times. The base
now carries the scored vintage's own nominal-GDP index; ten Tier 1 rows moved,
every pre-registered figure landed with a worst miss of \$0.08B, and the tier went
**15.0% → 15.6%** — the plan's own falsification condition, reported rather than
tuned away. **The plan's 9.1% / 1.0% endpoints embedded a step nobody had
built**, attributed to a preset flag that cannot move a validation row.

**#146 — the AGI-stated rows read SOI's AGI column.** A **unit mismatch**:
returns were selected by an AGI class boundary and then priced against an average
of *taxable* income. Three of six rows moved and three did not, each on its own
source's sentence. Tier **15.6% → 14.7%**, so the plan's H2 condition is
satisfied **by the pair and not by H2 alone**. The two Option 46 rows went
49.8% → 34.1% → **7.4%** and 37.4% → 17.9% → **−2.9%**. The rule is not the
flattering one and the lane declared it: the class's best row went **5.2% →
24.8%**, and moving the three held rows would read 17.8% for the tier.

**#143 — the corporate estimator range.** Presentation only; every artifact
byte-identical. A headline corporate run now prints all four published scores
converted to its own rate step and says where it sits among them. **In `derived`
mode the model lands inside the published span at the +7pp step every shipped
preset uses and outside it at +1pp**, where `reported` is outside at every step —
a second, independent reading for the open `CORPORATE_APP_MODE` decision.

**#145 — provenance.** Eighteen benchmarks judged one at a time: six revised,
twelve examined-and-left, one transcribed-and-confirmed, **no modelling change at
all**. Five of the six revisions make their row worse, which is the shape a
correct provenance pass has — the \$250,000 donut to CBO's **−\$1,426.8B**
(0.0% → **89.2%**), TCJA rates-only to CRS's **\$2,158.7B** (2.2% → **44.3%**),
and four others. **The sharpest result is a refusal the mechanism made rather
than the author**: a Tax Foundation cap-elimination figure is −\$3,200.0B to the
digit the carried target states, so the ledger rejected it as noise. `secondhand`
**12 → 7**, `model_estimate` **6 → 4**. A `retire` state is built, tested, and
**applied to nothing**, because withdrawing the two pharma rows would buy 18.5
points of "improvement" by deletion.

**Seven shipped presets moved**, each onto its own source's base or decade:
Warren Ultra-Millionaire Surtax −\$134.6B → **−\$456.0B**, High-Earner Medicare
Surcharge −\$166.5B → **−\$426.6B**, Progressive Millionaire Tax −\$354.6B →
**−\$878.8B**, and four generic presets by a uniform **+35.60%** (Flat Tax Reform,
Middle Class Tax Cut, Top Rate to 45%, Biden 2025 Proposal). The other 45 score to
the cent what they scored before. Build package totals moved for seven *more*
presets with no scored number moving at all, because Build quotes list prices.

**The Tier 1 CI gate was re-derived by the workflow's own rule and downward
only**: ceiling `ceil(14.7 × 1.25) = 19` → nearest 5 `= 20`, unchanged; floor
`23 − 1 = 22`, tightened from 21. **A per-class floor now runs beside it**
(`cold_holdout.py --max-class-mean-error`), one ceiling for each of the plan's
eight policy classes, because a pooled mean cannot see one class regressing while
the others carry it — which is what happened to `medicare_surcharge_2pp` in
Wave 7 and to `warren_ultramillionaire_surtax_3pp` in Wave B. Classes are derived
from each benchmark's own record, and the gate **fails if the battery contains a
class nobody gated**.

### Wave 7 — four measured mechanisms, four registered regressions, and a cold start (2026-09-06)

Ten PRs. Seven touch a model or a baseline: a **target-window memo with its own
minimal implementation** (**#126**), a **filing-status dimension** for the generic
income-tax path (**#127**), a **convention lane** settling the expenditure offset
direction on nine sources (**#128**), a **cold-start measurement** (**#129**, 🔵), a
**green-tier fix** to the baseline's corporate receipts line plus the dashboard's
blind spot (**#130**), a **new shape** for `repeal_ptc` (**#131**), and a **fitted
size distribution** in place of the decedent ladder (**#132**). Three are blue-tier:
Plotly dark mode (**#133**), Build frozen links (**#134**), and the footer scorecard
(**#135**). Records:
[`planning/memos/FY2022_TARGET_WINDOW.md`](../planning/memos/FY2022_TARGET_WINDOW.md),
[`planning/lanes/W7_filing_status_split.md`](../planning/lanes/W7_filing_status_split.md),
[`planning/lanes/W7_expenditure_offset_convention.md`](../planning/lanes/W7_expenditure_offset_convention.md),
[`planning/memos/COLD_START.md`](../planning/memos/COLD_START.md),
[`planning/lanes/FIX_baseline_corporate_path.md`](../planning/lanes/FIX_baseline_corporate_path.md),
[`planning/lanes/W7_ptc_repeal_shape.md`](../planning/lanes/W7_ptc_repeal_shape.md),
[`planning/lanes/W7_decedent_ladder.md`](../planning/lanes/W7_decedent_ladder.md);
§5.7 of [`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md)
carries the summary and the five findings.

**Six of the seven Tier 1 rows that moved got worse, all pre-registered, and the
tier mean still fell.** Neither calibrated tier changed population, which makes
this the first round in several where the constant-population reading *is* the
headline reading — and where both calibrated moves are **accuracy** rather than
composition. **No lane's branch figure is the merged one**: #126 and #132 move
the same Treasury row in opposite directions, so the lane docs report Tier 1 at
14.1%, 15.9% and 15.4%, each correct on its own branch and none of them 15.0%.

| Tier | Before (post-#122) | After (merged) |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 15.2% / 11.4% median / 16 within 15 / 22 within 25 | **26 @ 15.0% / 10.6% / 17 / 22** |
| Calibrated, fitted | 21 @ 1.7%, 21/21 within 15 | **21 @ 1.7%, 21/21** — 1.733% → 1.724%, one row; held in place **27 @ 5.6%, 25/27** |
| Unfitted module reconstructions | 34 @ 57.6% / 34.2% median / 9 within 15 / 13 within 25 | **34 @ 57.9% / 34.2% / 9 / 12** — same 34 rows, so **accuracy, not composition** |
| Calibrated, leave-one-out | 18 derivable @ 29.6% / 19.1% median / 8 within 15 | **18 @ 30.1% / 19.1% / 8** — `Expenditures` 35.7% → **37.5%**, registered |
| Distributional (7 tables) | 0.00–5.86pp (ARP 3.72) | **unchanged** |
| Scorecard rows | 81 (75 published); calibrated 55 (49) | **unchanged** |
| Calibrated provenance | 30 / 7 / 12 / 6 / 0 | **unchanged** |
| `revised_target_entries` / `EXAMINED_NOT_REVISED` | 16 / 6 | **unchanged** |
| Tier 1 error mass | 395.1 (capital gains largest at 104.5, 26.4%) | **390.7** — **the two AGI surtaxes largest at 87.2, 22.3%**; capital gains third at 82.0, 21.0% |
| Tier 1 CI gate | `--max-mean-error 20 --min-within-25pct 21` | **unchanged** — re-derives to itself: `ceil(15.0 × 1.25) = 19 → 20`, `22 − 1 = 21` |
| Tests | 3518 passed, 7 skipped | **3722 passed, 8 skipped** (`python -m pytest tests/ -q`) |

**The tail re-ordered again, and capital gains is no longer the tier's largest
error mass — the first time in the plan's history.** The eight largest rows are
`cbo_opt46_agi_surtax_1pp_20k` **49.8%**, `cbo_opt64_corporate_rate_1pp`
**44.5%**, `cbo_opt46_agi_surtax_2pp_100k` **37.4%**, `biden_capital_gains_39`
**32.8%**, `cbo_opt45_all_rates_1pp` 22.4%, `cbo_opt51_gains_at_death` 20.3%,
`warren_ultramillionaire_surtax_3pp` 19.0% and
`treasury_capgains_39_plus_stepup_elim.v2` 18.4%. **Payroll is not in the tail**
— the two Option 61 rows are 8.1% and 7.5%, the 19th and 20th rows by error.

**Per-case, the rows and presets that moved:**

| Row | Official | Before | After | Error |
|---|--:|--:|--:|--:|
| `cbo_opt46_agi_surtax_1pp_20k` (Tier 1) | −$1,440.1B | −$796.6B | **−$723.1B** | 44.7% → **49.8%** |
| `cbo_opt46_agi_surtax_2pp_100k` (Tier 1) | −$1,051.0B | −$881.7B | **−$657.5B** | 16.1% → **37.4%** |
| `cbo_opt45_top4_brackets_2pp` (Tier 1) | −$569.5B | −$671.6B | **−$498.7B** | 17.9% → **12.4%** |
| `biden_high_income_tax` (Tier 1) | −$245.9B | −$216.5B | **−$223.3B** | 12.0% → **9.2%** |
| `treasury_capgains_39_plus_stepup_elim` → `.v2` (Tier 1) | −$322.0B, unchanged | −$461.5B on FY2025–2034 | **−$381.1B on FY2022–2031** | 43.3% → **18.4%** |
| `cbo_opt51_gains_at_death` (Tier 1) | −$536.1B | −$432.8B | **−$427.5B** | 19.3% → **20.3%** |
| `biden_capital_gains_39` (Tier 1) | −$288.6B | −$379.2B | **−$383.2B** | 31.4% → **32.8%** |
| `repeal_ptc` (calibrated, unfitted) | −$1,100.0B | −$896.9B | **−$774.1B** | 18.5% → **29.6%** |
| `eliminate_mortgage` (calibrated, fitted) | −$300.0B | −$330.4B | **−$270.3B** | 10.1% → **9.9%** |
| 🏥 Repeal ACA Premium Credits (app preset) | — | −$896.9B | **−$774.1B** | +13.7%, Decision 6 caption |

- **PR #126: the FY2022 Green Book row is scored on the decade its own document
  covers, and the offset every doc quoted was wrong by twelve points.**
  `CBOScore.scoring_window_first_year` moves **the scorer's window and the
  policy's start together** (moving only the window truncates the head), and
  setting it is a supersede rather than an edit — `.v1` kept with `superseded_by`,
  `.v2` registered at the same −$322.0B, entry commit before scoring commit, which
  is `iija_2021_discretionary.v2`'s rule exactly. **28.7 of the row's 43.3 points
  are the window, not the "~17" the repository had been quoting**: the old figure
  discounted only the rate channel (`359.02 × 0.844354 + 102.45 = 405.6`,
  reproduced to the dollar by the new `scripts/window_offset_capgains.py`), and
  the death channel both grows with the same 5.80% net-worth CAGR and does **not**
  grow proportionally — a uniform discount gives $86.5B where the re-score gives
  $65.8B, because a fixed nominal per-donor exclusion is a step function whose
  bite moves faster than the stock. The control, `biden_capital_gains_39`, has an
  offset of **exactly zero to the cent**. And **18.4% is not accuracy either**: it
  nets Treasury's $66.0B booked across FY2022–24 against the model's $6.1B — the
  model's enactment year is a $59.8B transitory revenue *loss* — against $106.4B
  of over-prediction across FY2025–2031. **The same mechanism would take IIJA
  18.2% → 0.3%**; the memo publishes that number and leaves the `.v3` decision to
  the owner, because a lane may not take a second target decision by implication.

- **PR #127: statutory thresholds are stated per filing status, and now the model
  can express one.** `TaxPolicy.affected_income_threshold` was a scalar and
  `IRSSOIData` read only Table 1.1, which has no filing-status dimension, so one
  status's floor was applied to all four populations — at CBO Option 46
  alternative 1 taxing 46.1M joint returns from $20,000 where JCT starts them at
  $40,000, **$839.8B of base, 9.2% of the whole**.
  `scripts/build_filing_status_data.py` transcribes IRS SOI **Table 1.2** and
  `get_bracket_distribution_by_status` takes only its *composition* onto Table
  1.1's totals, so a uniform threshold reproduces the pooled path to the cent.
  **Three of the four rows got worse and that is the finding**: `opt46_2pp`'s old
  **16.1% was two errors cancelling a third** — the split alone gives 37.4%, an
  AGI base (which is what CBO's text specifies) 21.6%, and a base grown at CBO's
  own nominal GDP rather than frozen at tax year 2023 **1.0%**. Both remaining
  terms move rows with no filing-status boundary, so each is its own lane. Two
  more findings: the single-threshold approximation was **not** uniformly generous
  — the Green Book row's married-filing-separately floor is $175,000 *below* the
  amount the model applied, so that base had been under-counted — and SOI Tables
  1.1 and 1.2 disagree about taxable income by **$319.2B** while agreeing exactly
  on returns and AGI, which neither table mentions.

- **PR #128: the expenditure offset's direction is now read off the sources, one
  reform at a time.** "One direction" was the defect, not "which direction": CBO's
  Option 49 gives four alternatives over the same deductions **three different
  behavioural directions**, and its charitable option reverses its own verdict for
  a *floor* design. `TaxExpenditurePolicy` carries a per-reform `direction` with
  the source sentence attached — **magnify** for Option 56, the 28% charitable
  benefit-rate ceiling, SALT elimination and SALT-cap repeal; **erode** for
  mortgage (Poterba & Sinai's own 85%), step-up, retirement and like-kind. Only
  `eliminate_mortgage` moved and **zero presets** did. The registered price is the
  leave-one-out suite, and the reason is worth keeping: the old −5.1% was **two
  errors cancelling**, since the held-out annual is JCT's $25.0B against the
  fitted $26.2B — a static path 4.5% *low* — and magnifying it by 10% put the
  score 5.1% *high*. Unpredicted finding: **the module's six fitted constants
  disagree about whether the convention exists**, three fitted so the *static*
  path hits the target and three so the *magnified* score does. And a **sixth**
  sign defect turned up in `estimate_expenditure_revenue()`, which aggregates in
  revenue space and was adding a deficit-space offset — a sign contract enforced
  at the two ends of a pipeline says nothing about the middle of it. **Magnitudes
  remain unsourced**; item 8 is closed on direction and open on magnitude.

- **PR #130: every baseline vintage now has its own corporate receipts line, and
  nothing scored moved.** `_load_from_data_sources` set
  `base_corporate_tax = base_individual_income_tax × 0.18` and
  `_project_corporate_tax` grew it at **4.88%/yr** against CBO's own **1.21%**,
  neither term taking a vintage — so under `use_real_data=True`, the app's
  default, all three vintages started from **$386.62B to the cent** while
  `use_real_data=False` returned three different figures, the mode named "real
  data" being the one with no vintage in it. February 2024 now **is** CBO
  publication 59710 Table 1-1; the other two keep the reconstruction from their
  own base year; `CORPORATE_RECEIPTS_SOURCING` grades all three so a
  reconstruction cannot be reported as CBO's. All 26 out-of-sample rows, both
  calibrated tiers, all 81 scorecard entries, the donor matrix, 53 presets and 16
  Tailor combinations are **byte-identical**; what moved is the baseline *behind*
  them — Ask's ten-year deficit **$30,020.7B → $29,529.1B**, end-of-window
  debt/GDP **104.8% → 103.8%**, the deficit moving further than the revenue
  because $58.3B is interest not paid on debt not issued. **Second half:**
  `run_validation_dashboard.py` had printed Tier 1 and leave-one-out and nothing
  about the 55 calibrated rows between them, which is why PR #119 could move both
  calibrated tiers and leave it byte-identical. It now prints a calibrated block
  with twelve reconstruction sub-populations, and `declared_calibrated_to_target`
  makes the honest held-in-place reading computable: **27 at 5.6%**, not the 37 at
  15.5% that folding in all 16 revised rows would give.

- **PR #131: a repeal of §36B now removes the credit CBO projects.**
  `create_repeal_ptc`'s $83.0B/yr was `1100 / (1.10 × Σ 1.04ᵗ)` — the carried
  target run backwards through the engine's growth factor and the inverted offset
  PR #119 corrected. **And it looked fine, which is the finding**: 3.9% from CBO's
  own ten-year total while being 21% low in FY2026 and 21% high in FY2028, because
  a smooth 4% ramp cannot see the cliff the ARPA/IRA expiry puts in the credit —
  and the app shows the annual profile, the distributional tables and the dynamic
  feedback off that same series. The static path is now CBO/JCT publication
  **51298** Table 2's own annual cost (both legs, two vintages transcribed, an
  untranscribed vintage **raising** rather than falling back) times
  (1 − **19.28%**) of offsetting effects from publication **60437**. The whole
  $326B of movement is three published steps and not one dollar of residual. **The
  refusal to adopt −$1,100B is now demonstrated rather than argued**: the same
  mechanism on the June 2024 vintage and window with no offset returns $1,143.0B
  against the $1,142B PR #122 traced — **0.09%**.

- **PR #132: the decedent ladder is replaced, and the hypothesis behind it is
  disproved.** Five point masses reading three published carve-out step functions
  at each class's *mean* estate became a **piecewise-Pareto size distribution of
  net worth at death**, fitted to the Distributional Financial Accounts' own
  percentile-group aggregates (each reproduced to 1e-9), with the published wealth
  breakpoints forced in as quadrature edges. **Seven of eighteen published rows
  had never been evaluated**, including the whole $1M–$5M band both Green Book
  exclusions sit in; six are now alive. **But the $1M → $5M step got bigger,
  82.26 → 85.02**, and the direction is not an accident: `max(0, gain − E)` is
  convex in the gain, so a mean-preserving spread *raises* the taxable excess — a
  sharper schedule makes an exclusion cost **more**. **What moves it is the
  decedent headcount**: `estate_flow_rate` is Poterba & Weisbenner's *dollar* flow
  of estates used as a *headcount* rate, giving 408,532 decedents against roughly
  3.09 million NCHS deaths, and about twice the shipped count reproduces
  Treasury's own step to within two billion. The fit also **refuses below the top
  decile and says so twice**. Two Tailor figures moved by 2.6% and 1.2%, and the
  caption shipped anyway.

- **PRs #129 and #135: the cold start was measured, and it was the footer.**
  Network is ruled out at **0.55s median**, ~3% of the observed ~20s. Import
  ordering was real and is fixed — `app.py` named a `fiscal_model` submodule at
  module scope, so **time to first paint went 1.593s → 0.022s** and
  modules-at-import 1,901 → 586, pinned by five subprocess checks that all fail on
  the pre-change file. **The largest term was one nobody had looked for**: the
  page footer ran every specialized validator over all 81 scorecard rows to print
  one clause — **8.68s of the landing page's 9.38s first script run**. PR #135
  closed it on a third option neither candidate in the memo offered: the count is
  a **generated artifact** (`scripts/build_validation_headline.py` →
  `headline_counts.json`), read with stdlib `json` and pinned by a test that
  recomputes the scorecard, so the landing page's first run went **8.404s →
  0.668s** and the clause still prints on the *first* run. **A cheap registry
  count cannot be made exact**, which is why: `published_entries` counts rows the
  runners actually returned, so it would over-report by exactly the number of
  benchmarks currently failing to score. Still open: the **Cloud-sleep half** —
  Community Cloud apps sleep after 12 hours and do not wake by themselves, so for
  a slept app no app-side work touches the first visitor — and the **scored**
  route at ~10.6s, whose 6.555s goes to `get_validation_badge → _scorecard_index`
  and needs each row's figures rather than a count.

- **PRs #133 and #134: the charts follow the page, and Build packages freeze.**
  20 of 21 chart sites are themed through `theme_figure`, reading the ⚙ toggle's
  own `dark_mode` flag rather than `st.context.theme` (which reports the
  *Streamlit* theme, always light in this deployment, and would have made the
  charts disagree with the page); values are written at **layout** level, because
  `st.plotly_chart(theme="streamlit")` merges Streamlit's own layout over any
  custom template. Light mode is pinned byte-identical two ways and contrast is
  measured rather than asserted. And `frozen=1` now holds a lock on `/build`:
  `?policies=&target=&metric=` plus the shared `baseline=&engine=&spec=&mode=`
  stamps, re-applied on **every** rerun, with every input disabled and **the
  exports still live**, because an export is not an edit. `?values=`/`?vector=`
  links freeze too, since the composer is deterministic, and the emitted link
  resolves to `policies=` so a re-scored catalog cannot recompose an assignment
  already handed out.

### The behavioural-offset sign sweep, and the corporate follow-through (2026-09-05)

Four PRs, and only two of them touch a model: a **cross-cutting sweep** of the
behavioural-offset sign contract (**#119**), a **research memo** on the published
per-point corporate yields that changed no code (**#120**), a **modelling lane**
projecting the corporate base off the scored vintage (**#121**), and a
**provenance pass** on the corporate and PTC targets (**#122**). Records:
[`planning/lanes/SWEEP_offset_sign.md`](../planning/lanes/SWEEP_offset_sign.md),
[`planning/memos/CORPORATE_PER_POINT_YIELD.md`](../planning/memos/CORPORATE_PER_POINT_YIELD.md),
[`planning/lanes/W6_corporate_base_projection.md`](../planning/lanes/W6_corporate_base_projection.md),
[`planning/lanes/PROVENANCE_corporate_ptc.md`](../planning/lanes/PROVENANCE_corporate_ptc.md);
§5.6 of [`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md)
carries the summary and the four findings.

**One Tier 1 row moved and both calibrated tiers changed population.** Read the
constant-population figures beside the headline means, because #119 and #122 both
moved `trump_corporate_15` — in opposite directions, for different reasons.

| Tier | Before (Wave 5) | After (merged) |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 15.9% / 11.4% median / 16 within 15 / 22 within 25 | **26 @ 15.2% / 11.4% / 16 / 22** |
| Calibrated, fitted | 23 @ 1.6%, 23/23 within 15 | **21 @ 1.7%, 21/21** — held in place, **23 @ 7.7%, 21/23** |
| Unfitted module reconstructions | 31 @ 56.6% / 29.9% median / 9 within 15 | **34 @ 57.6% / 34.2% / 9** — **57.4% on the 33 rows held before #122**, **56.6% on the 31 held before #119** |
| Calibrated, leave-one-out | 18 derivable @ 29.6% / 19.1% median / 8 within 15 | **byte-identical output**, on all four branches |
| Distributional (7 tables) | 0.00–5.86pp (ARP 3.72) | **unchanged** |
| Scorecard rows | 80 (73 published) | **81 (75 published)**; calibrated 55 (49 published) |
| Calibrated provenance | 30 / 5 / 12 / 7 / 0 | **30 / 7 / 12 / 6 / 0** |
| `revised_target_entries` | 15 | **16** |
| `EXAMINED_NOT_REVISED` | 5 | **6** |
| Tier 1 error mass | 412.9 over 26 (corporate largest at 62.3, 15.1%) | **395.1** (capital gains largest at **104.5, 26.4%**; corporate **44.5, 11.3%**) |
| Tier 1 CI gate | `--max-mean-error 20 --min-within-25pct 21` | **unchanged** — re-derives to itself on 15.2% / 22 |
| Tests | 3415 passed, 1 skipped | **3518 passed, 7 skipped** (`python -m pytest tests/ -q`) |

**The tail re-ordered and corporate is no longer the largest row.** The four
largest are now `cbo_opt46_agi_surtax_1pp_20k` at **44.7%**,
`cbo_opt64_corporate_rate_1pp` at **44.5%**,
`treasury_capgains_39_plus_stepup_elim` at **43.3%** and `biden_capital_gains_39`
at **31.4%**. The AGI-surtax row has not moved through six waves; it became the
largest because corporate fell past it.

**Per-case, the rows and presets that moved:**

| Row | Official | Before | After | Error |
|---|--:|--:|--:|--:|
| `cbo_opt64_corporate_rate_1pp` (Tier 1) | −$135.7B | −$220.3B | **−$196.1B** | 62.3% → **44.5%** |
| `trump_corporate_15` (calibrated) | $1,920B → **[+$595.0B, +$673.1B]** | +$1,918.0B | **+$1,491.8B** | 0.1% → 22.3% → **121.6%** |
| `repeal_ptc` (calibrated) | −$1,100.0B | −$1,096.2B | **−$896.9B** | 0.3% → **18.5%** |
| `biden_corporate_28_fy2022` (**new**) | −$857.8B | — | **−$1,397.2B** | **−62.9%** |
| `biden_corporate_28` (calibrated, fitted) | −$1,347.0B | −$1,397.2B | unchanged | 3.7%, now labelled a **scope** disagreement |
| 🏢 Trump Corporate 15% (app preset) | — | +$1,690.6B | **+$1,314.9B** | −22.2%, Decision 6 caption |
| 🏥 Repeal ACA Premium Credits (app preset) | — | −$966.2B | **−$790.5B** | +18.2%, Decision 6 caption |

- **PR #119: seven of fifteen behavioural offsets were against the engine's
  contract.** `scoring_engine.py` books
  `deficit_after_behavioral = static_deficit + behavioral` on the **static
  revenue** effect, so a same-signed offset erodes and an opposite-signed one
  magnifies. Probed at the function (`f(+100)`, `f(−100)`) *and* at the score,
  three modules were **inverted** — `AMTPolicy`, `EstateTaxPolicy`,
  `PremiumTaxCreditPolicy`, all three carrying the identical comment pair
  `# Reduces revenue gain` / `# Reduces revenue loss` above a
  `return -total_offset`, one copy-paste in three files — and four were
  **`abs()`-ed**: `CorporateTaxPolicy` in `reported` (the app default), the
  `TaxCreditPolicy` fallback branch, `IRSEnforcementPolicy` and
  `InternationalTaxPolicy`. AMT booked **25% more** than its own static in both
  directions. Six were fixed with `math.copysign`; `TaxExpenditurePolicy` is kept
  opposite-signed as a **sourced convention**, cited to CBO 60557 Option 56, whose
  text has both channels raising revenue — and its size is now measured (+5% on a
  SALT elimination, +20% on Option 56). Two shipped presets moved with a caption
  computed from the scored result; the other 51 score to the cent, and both moved
  presets' badges dropped (Excellent → Poor, Excellent → Acceptable), which is the
  correct reading. `tests/test_offset_sign_contract.py` is the new gate: **92 tests
  (86 passing, 6 skipped)** probing ±$100B in both directions, plus a coverage grep
  that fails if any class defining `estimate_behavioral_offset` is missing from the
  case list.
  **Strict readiness then failed on CI where it passes on `main`**, and the owner
  chose **reclassify, don't retune, don't exempt**: `trump_corporate_15` and
  `repeal_ptc` became `calibrated_to_target=False`, because a constant that
  reproduced its target only through a defect is not a calibration to that target.
  **The lesson in §7.5**: the failure was invisible locally because Python 3.14
  fails the runtime check *first* and masks everything after it, so a byte diff of
  the output showed nothing — *"identical to main" is only evidence when the
  check being compared can distinguish them.*
- **PR #120: the corporate memo, no code.** 18 published corporate-rate estimates
  across 10 vintages, transcribed with page references and annual paths to
  `fiscal_model/data_files/validation/corporate_rate_scores.csv` and printed by
  `scripts/corporate_yield_reconciliation.py`. Three claims in `cbo_opt64`'s
  `known_limitations` refuted: the split is **JCT vs Treasury OTA**, not CBO vs
  Treasury (every corporate-rate option in every *Options* volume carries "Data
  source: Staff of the Joint Committee on Taxation"); Treasury's 28% row has
  bundled a **GILTI step** since the FY2023 edition, so it is not rate-only; and
  per-point dollars are not comparable across rate levels or scopes — on the
  implied marginal base the record is Tax Foundation 55.1%, JCT 55.9%, PWBM 64.4%,
  Treasury 79.5%, **model 90.8%**. JCT's 14-point cut from 35% and its 1-point
  increase from 21% imply marginal bases of $963.2B and $963.0B, so nothing
  supports a yield rising with the step. And **Option 64 carries no
  income-and-payroll offset footnote though the facing Option 63 does**, which
  refutes the old "largest unmodelled channel" claim outright.
- **PR #121: the corporate base is projected off the vintage, not aged at 4%/yr.**
  Base = CBO's February 2024 corporate receipts path (pub. 59710 Table 1-1) ×
  **4.80133** base-$/receipts-$ anchored on SOI TY2022 ÷ MTS FY2022, with a §6655
  convolution for the fiscal-year phase. `cbo_opt64` **62.3% → 44.5%** against a
  pre-registered band of 42 ± 4; Tier 1 **15.9% → 15.2%** with only that row
  moving; derived `biden_corporate_28` **−7.81% → +4.04%**. The window-average
  marginal share fell **90.8% → 80.8%**, closing an inconsistency independent of
  any target — the old aging grew the base 3.4× faster than the receipts it is a
  share of, so by FY2033 it priced a point against *more* base than the baseline
  implies exists. `derived` only, so no shipped number moved and no caption was
  owed. **Its finding**: `CBOBaseline.generate().corporate_income_tax` grows at
  **4.88%/yr** and, under `use_real_data=True`, returns an **identical** path for
  all three vintages. Nothing scored reads it today; it is a 🟢-tier defect and a
  carry-over.
- **PR #122: the corporate and PTC targets, moved onto documents or left with a
  reason.** No model output changed. `biden_corporate_28` became
  `line_item_differs` through a new **`scope_differs`** kind — the figures agree to
  **0.2%** (Treasury prints $1,349,941M) and the *reforms* do not, because the
  row's own chapter has moved the GILTI effective rate with the statutory rate
  since FY2023 while the factory sets `gilti_rate_change=0.0`; the target did not
  move, because the GILTI leg's size is never printed. A `line_item_differs` row
  must now carry a figure gap wider than tolerance **or** a filled `scope_differs`,
  never neither. `biden_corporate_28_fy2022` was registered as the module's second
  published target and **never to be fitted** — the only *rate-only* corporate row
  any Green Book prints, and deliberately **not** added to `KNOWN_SCORES`, because
  `assistant/benchmarks.py` would have turned a 2021-vintage figure into an
  interpolation anchor for the shipped Ask assistant. `cbo_opt64`'s estimator was
  corrected to **JCT** and its `known_limitations` rewritten, with the §174 anchor
  inflation sized at **11.1%** (an upper bound that takes the row to ~46%, not to
  CBO). `trump_corporate_15` was superseded to the published range
  **[+$595.0B, +$673.1B]** — PWBM Table 1 and Tax Foundation Table 2, printed side
  by side by CRFB — anchored on Tax Foundation's because it is a standalone
  analysis of this one reform rather than a stacked row in a whole-campaign
  package; the model sits **$818.7B outside**, and a third of that is bonus
  depreciation (+$294.2B), which neither published figure includes and which is not
  adjusted away because summing two rows of PWBM's table would be constructing a
  target rather than reading one. The preset's description, which had been quoting
  this model's own output back at users as "~$1.9T", now states the published
  range. And `repeal_ptc` was **examined and left**: its −$1,100B traces to
  CBO/JCT pub. 51298 Table 2's **$1,142B**, 3.8% away — a baseline projection in a
  repeal-score column, whose adoption would take the row from 18.5% to 21.5%. No
  scored repeal of §36B exists in any CBO or JCT publication, including the
  September 2025 marketplace menu (pub. 61734).

**Decision 1's corporate comparison now points the other way, and the owner
kept `reported`.** Measured on the merged tree, where both PR #121's base
projection and PR #122's moved targets apply, the module reads **reported 62.75%
against derived 61.43%** on three published targets — derived leads, narrowly, by
winning the FY2022 rate-only row and losing a little on the other two. The flip
was built and pre-registered as **PR #124** (`planning/lanes/DECISION1_corporate_mode.md`
on that branch; every moved number landed on its prediction) and **closed
unmerged on 2026-09-05 by owner decision**: on this benchmark set the mean cannot
discriminate — derived wins one row of three, rows one and two are the *same
reform on the same window* with published targets 57% apart, so one model number
is scored against both and "winning" means sitting lower rather than tracking a
vintage, and row three is missed by more than 100% in both modes. Flipping would
also have left `biden_corporate_28` a fitted row scored by a path with nothing
fitted in it, which no rule covers. **`CORPORATE_APP_MODE` stays `reported`**;
the override and its revisit trigger — a rate-only published 28% score on a
carried vintage — are recorded in `planning/MODELING_IMPROVEMENT.md` §6.2 item 33.
Neither figure is small, and the comparison has reversed three times in four PRs —
twice because a row whose target was the model's own output moved.

### Modelling Wave 5 — a payroll base that is earnings, a corporate base that is published, a realizations base that grows; plus frozen classroom links and one app scoring window (2026-09-05)

Three modelling lanes on disjoint files, plus two blue-tier PRs and the
coordinator's gate re-derivation. **Wave 5 is not in the plan's sequencing** — it
is three of §6.2's carry-over items taken in parallel. Every lane pre-registered
its expected movement in [`planning/lanes/`](../planning/lanes/) **before**
touching code and appended an outturn afterwards; §5.5 of
[`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md) carries
the summary and the four findings. PRs **#111** (frozen assignment links),
**#113** (payroll at the margin), **#114** (corporate at the margin), **#115**
(app default scoring window), **#116** (preferential rate at the margin),
**#117** (CI gate).

**Only Tier 1 moved, and that is the point.** No target moved and no constant was
retuned, so 0 of the 23 fitted rows and 0 of the 31 reconstruction rows changed
and `run_loo.py --donor-matrix` is byte-identical — a falsification test each
lane registered in advance and each passed. It is the first wave in which only
Tier 1 moved, so there is no composition to net out.

| Tier | Before | After |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 18.0% / 12.6% median / 14 within 15 / 21 within 25 | **26 @ 15.9% / 11.4% / 16 / 22** |
| Calibrated, fitted | 23 @ 1.6%, 23/23 within 15 | **unchanged — 0 rows moved** |
| Unfitted module reconstructions | 31 @ 56.6% / 29.9% median / 9 within 15 | **unchanged — 0 rows moved** |
| Calibrated, leave-one-out | 18 derivable @ 29.6% / 19.1% median / 8 within 15 | **byte-identical output** |
| Distributional (7 tables) | 0.00–5.86pp (ARP 3.72) | **unchanged** |
| Scorecard rows | 80 (73 published) | **unchanged** |
| `revised_target_entries` | 15 | **15** — no target moved |
| Tier 1 error mass | 468.1 over 26 (payroll largest at 109.6, 23.4%) | **412.9** (capital gains largest at **104.5, 25.3%**; payroll **15.6, 3.8%**) |
| Tier 1 CI gate | `--max-mean-error 25 --min-within-25pct 20` | **`20 / 21`**, both tightening |
| Tests | 3322 passed, 1 skipped | **3415 passed, 1 skipped** (`python -m pytest tests/ -q`) |

**Per-case, the rows that moved:**

| Row | Official | Before | After | Error |
|---|--:|--:|--:|--:|
| `cbo_opt61_new_payroll_tax_1pct` (Tier 1) | −$1,281.5B | −$1,975.0B | **−$1,378.2B** | 54.1% → **7.5%** |
| `cbo_opt61_new_payroll_tax_2pct` (Tier 1) | −$2,540.0B | −$3,950.0B | **−$2,745.0B** | 55.5% → **8.1%** |
| `cbo_opt47_ltcg_qdiv_2pp` (Tier 1) | −$103.3B | −$57.1B | **−$92.5B** | 44.8% → **10.5%** |
| `biden_capital_gains_39` (Tier 1) | −$288.6B | −$240.5B | **−$379.2B** | 16.7% under → **31.4% over** *(pre-registered regression)* |
| `treasury_capgains_39_plus_stepup_elim` (Tier 1) | −$322.0B | −$322.7B | **−$461.5B** | 0.2% → **43.3% over** *(pre-registered regression; the 0.2% was two errors cancelling)* |
| `cbo_opt64_corporate_rate_1pp` (Tier 1) | −$135.7B | −$199.6B | **−$220.3B** | 47.1% → **62.3%** *(pre-registered regression)* |
| 💊 Expand Drug Negotiation (app preset) | — | −$33.5B | **−$41.8B** | one more post-2029 year in the FY2026–2035 window |
| 💊 Comprehensive Drug Reform (app preset) | — | −$150.5B | **−$158.9B** | same |
| Tailor: +2pp all brackets / +5pp all brackets / +5pp above $1M / 39.6% above $1M + step-up repeal | — | −$56.4B / −$110.9B / −$22.3B / −$490.7B | **−$91.4B / −$183.7B / −$46.9B / −$626.9B** | Decision 6 caption ships with them |

- **PR #113: the payroll base is now earnings, not a receipts total divided by
  the wrong rate.** The two CBO Option 61 rows went **54.1% / 55.5% → 7.5% /
  8.1%**, the largest single move of the wave, and reproduced the lane's hand
  arithmetic to the decimal. **The plan's own scoping was wrong on both halves**:
  §2.1 called for "employer-share incidence + income-tax offset", and CBO's
  option text says the tax "would be paid entirely by employees" — adding that
  offset would have moved the model *further* from the target, for a reason the
  source explicitly rules out. The real defect was `$400B / 2.9% = $13,793B`,
  Medicare receipts divided by a rate that does not raise all of them, with the
  0.9% Additional Medicare Tax's own $15B sitting four lines above it in the same
  dict. The base is now CBO's February 2024 wage path × the Trustees'
  covered-earnings ratio. **A second module was found with an inverted
  behavioural-offset sign** — `trade.py` was the first, in Wave 3 — and neither
  was found by a test, because both modules' calibrated factories zero the
  elasticity.
- **PR #114: the corporate rate is priced on a published base, and the row got
  worse on purpose.** `cbo_opt64_corporate_rate_1pp` **47.1% → 62.3%**,
  pre-registered and landed to the decimal along with all fifteen other
  registered rows. The derived path uses IRS SOI Table 11's income subject to tax
  ($2,879.1B, TY2022), realized at SOI's own after/before-credits ratio and
  settled on IRC §6655's calendar. **The fitted $1,900B it replaced was not a
  wrong concept but a stale vintage**, within 3% of SOI's TY2018 figure — and it
  was two errors, a base 34% too small against an offset well below what the
  published semi-elasticity implies at 7pp, which nearly cancel at 7pp and do not
  at 1pp. What is left is a disagreement between documents: CBO 60557 prices a
  point at **$135.7B** over the window and Treasury's FY2025 Green Book at
  **$192.8B**, with the *larger* rate change carrying the *larger* per-point
  yield. `CORPORATE_APP_MODE` stays `reported` under Decision 1 (1.92% against
  9.67%), so nothing a user sees moved. Two findings recorded and not acted on:
  **`corporate.py`'s offset returns `abs(static_effect)`**, so a shipped rate-cut
  preset books a behavioural response that makes the cut *more* expensive (the
  third module with an offset defect, now pinned by a test in both behaviours),
  and **the corporate module has no leave-one-out row at all**.
- **PR #116: the realizations base grows with the stock it is a flow off.**
  `R(t) = h · A(t)` at the module's own 5.8% net-worth CAGR, introducing no new
  constant, closed **34.3 of CBO Option 47's 44.8 points, to 10.5%**, with no
  elasticity, bracket, threshold or rule touched. The obvious hypothesis was
  **refuted** by arithmetic already in the tree: SOI Table 3.5's preferential
  columns *exceed* the whole year's realized gains in both vendored years (1.046
  and 1.189), so they already contain qualified dividends, and adding a column
  would have double-counted $313–336B by being wrong twice. The same projection
  was registered as a **net Tier 1 regression** on the two Green Book rows and
  landed inside both bands. **The FY2022 row's old 0.2% was never accuracy** —
  Wave 4's own lane doc recorded it as two errors cancelling, and this lane
  removed the first — and about **17 of its 43 points are the window** it is
  scored on (target FY2022–2031, model FY2025–2034). Four Tailor rows moved
  26–110%, so a Decision 6 caption ships with them; the reconstruction scenarios
  and the CapitalGains leave-one-out are byte-identical, because a projection is
  a property of the base's vintage and those rows carry 2018 and 2021 vintages.
- **PR #111: frozen assignment links.** `frozen=1` beside the provenance stamps
  a share link already carried (`baseline=&engine=&spec=&mode=`) pins vintage,
  engine, dynamic and policy on `/explore` and `/tailor`, so a whole class hands
  in one set of numbers; the pinned controls render disabled under a "🔒 Frozen
  for this assignment" banner with a provenance line under the number. A link
  frozen on a vintage this deployment is not serving **refuses to score** and
  names both vintages, rather than falling back quietly — as do a `frozen=1` with
  no `baseline=` and an unknown `engine=` token. `?classroom=1` on a result
  surface reveals the instructor control that emits one. Blue tier: no scoring
  change, every existing URL preserved. Deliberately left out: **Build packages
  are not freezable**, and the **Data & methodology options are not pinned**.
- **PR #115: one app scoring window, FY2026–FY2035.** `APP_DEFAULT_START_YEAR =
  2026` now routes through every app surface and the API's `budget_window`; the
  window was never chosen before, it was whatever `Policy.start_year` happened to
  be, so Explore and Tailor could render different windows off the same baseline.
  Presets move with `max(policy.start_year, APP_DEFAULT_START_YEAR)`, so a
  factory stating a later effective year keeps it. **The library defaults stay at
  2025**, because each benchmark is scored over the window its own document used
  and moving one would be a target revision with its own ledger. Exactly one
  validation path read a default — the five sectoral runners pinned their scorer
  but not their policy — and it was fixed in a separate first commit that leaves
  all five scripts byte-identical. Two pharma presets moved by one calendar year,
  correctly.
- **PR #117: the Tier 1 CI gate, re-derived by the workflow's own rule.**
  `--max-mean-error 25 --min-within-25pct 20` → **`20 / 21`** (ceiling
  `ceil(15.9 × 1.25) = 20`; floor `22 − 1 = 21`). Both tighten. A modelling lane
  never touches the yardstick, so the coordinator re-derives it separately.

**Every Wave 5 module keeps `reported` as its app default under Decision 1.** The
only shipped numbers that moved are the four Tailor capital-gains rows, with
their Decision 6 caption, and the two pharma presets the window change carried
forward a year.

### Modelling Wave 4 — the death channel's carve-outs, CBO's household universe, Option 56's indexation, Part D's three channels, statutory AMT phase-outs, thirteen targets onto their documents (2026-09-05)

Six lanes on disjoint files plus a target-provenance lane and the coordinator's
gate re-derivation. **Wave 4 is not in the plan's sequencing** — it is six of
§6.2's carry-over items taken in parallel. Every lane pre-registered its expected
movement in [`planning/lanes/`](../planning/lanes/) **before** touching code and
appended an outturn afterwards; §5.4 of
[`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md) carries
the summary, the three findings and the five missed pre-registrations. PRs
**#104** (distributional households), **#105** (Option 56 excess share), **#106**
(AMT phase-outs), **#107** (target provenance), **#108** (gains at death),
**#109** (pharma Part D), **#110** (CI gate).

**Validation tiers moved, and two of the four changed population — so the
like-for-like readings are printed beside them, and in this wave both printed
means fell for reasons that are not improvements:**

| Tier | Before | After |
|---|---|---|
| Out-of-sample, pre-registered | 26 @ 31.0% / 15.1% median / 13 within 15 / 19 within 25 | **26 @ 18.0% / 12.6% / 14 / 21** |
| Calibrated, fitted | 28 @ 2.0%, 28/28 within 15 | **23 @ 1.6%, 23/23** — or **28 @ 3.0%, 27/28** with Wave 4's five revised rows held in place (29 @ 5.2%, 27/29 with the TCJA-AMT row too) |
| Unfitted module reconstructions | 26 @ 61.8% / 38.0% median / 5 within 15 | **31 @ 56.6% / 29.9% / 9** — but **65.7% / 40.5% over the same 26 rows**, i.e. *worse* |
| — sectoral presets | 14 @ 81.0% / 38.0% median | **15 @ 82.6% / 39.0%** (**88.2%** over the 14) |
| — 8 P.L. 119-21 line items | 35.8% | **unchanged** |
| — 3 capital-gains scenarios | 39.6% | **unchanged** |
| — TCJA AMT relief | 66.8% | **unchanged** |
| — Wave 4 provenance arrivals | — | **5 @ 9.4%** |
| Calibrated, leave-one-out | 18 derivable @ 28.4% / 16.5% median / 9 within 15 | **18 derivable @ 29.6% / 19.1% / 8** — every bit of it a *target* movement, no derivation moved |
| — `Credits` | 20.5% | **18.5%** |
| — `Expenditures` | 30.2% | **35.7%** |
| Not cross-validatable | 4 | **unchanged** |
| Distributional (7 tables) | 0.00–7.77pp | **0.00–5.86pp** (ARP 7.77 → **3.72**) |
| Scorecard rows | 80 (73 published) | **unchanged** |
| `revised_target_entries` | 3 | **15** |
| `line_item_differs` (calibrated) | 13 | **5**, each with a written verdict |
| Provenance (calibrated) | 19 / 13 / 15 / 7 / 0 | **30 / 5 / 12 / 7 / 0** |
| Tier 1 CI gate | `--max-mean-error 40 --min-within-25pct 18` | **`25 / 20`** |
| Tests | — | **3322 passed, 1 skipped** (`python -m pytest tests/ -q`) |

**Per-case, the rows that moved:**

| Row | Official | Before | After | Error |
|---|--:|--:|--:|--:|
| `treasury_capgains_39_plus_stepup_elim` (Tier 1) | −$322.0B | −$1,022.3B | **−$322.7B** | 217.5% → **0.2%** |
| `biden_capital_gains_39` (Tier 1) | −$288.6B | −$678.1B | **−$240.5B** | 134.9% → **16.7%** |
| `cbo_opt51_gains_at_death` (Tier 1) | −$536.1B | −$581.2B | **−$432.8B** | 8.4% → **19.3%** *(worse, pre-registered as a regression)* |
| `cbo_opt56_employer_health_income_only` (Tier 1) | −$697.0B | −$529.9B | **−$605.8B** | 24.0% → **13.1%** |
| `biden_high_income_tax` (Tier 1, **target revised**) | −$252.0B → **−$245.9B** | −$216.5B | −$216.5B | 14.1% → **12.0%** |
| `expand_drug_negotiation` (Tier 2b) | −$500.0B | −$371.5B | **−$33.5B** | 25.7% → **93.3%** *(worse, by design)* |
| `international_reference_pricing` (Tier 2b) | −$100.0B | −$746.2B | **−$801.0B** | 646.2% → **701.0%** *(worse, by design)* |
| `universal_insulin_cap` (Tier 2b) | +$11.4B | +$7.0B | +$7.0B | **39.0%**, unchanged to the cent |
| `eliminate_salt` (fitted → Tier 2b, **target revised**) | −$1,200.0B → **−$1,621.0B** | −$1,260.3B | −$1,260.3B | 5.0% → **22.3%** |
| `repeal_salt_cap` (fitted → Tier 2b, **target revised**) | +$1,100.0B → **+$1,169.0B** | +$1,155.6B | +$1,155.6B | 5.1% → **1.2%** |
| `biden_eitc_childless` (fitted → Tier 2b, **target revised**) | +$178.0B → **+$162.6B** | +$178.0B | +$178.0B | 0.0% → **9.5%** |
| `extend_enhanced_ptc` (fitted → Tier 2b, **target revised**) | +$350.0B → **+$335.0B** | +$366.2B | +$366.2B | 4.6% → **9.3%** |
| `ira_enforcement` (fitted → Tier 2b, **target revised**) | −$200.0B → **−$180.4B** | −$188.9B | −$188.9B | 5.5% → **4.7%** |
| `biden_gilti_reform` (Tier 2b, **target revised**) | −$280.0B → **−$373.9B** | −$230.3B | −$230.3B | 17.8% → **38.4%** |
| `fdii_repeal` (Tier 2b, **target revised**) | −$200.0B → **−$158.0B** | −$110.7B | −$110.7B | 44.7% → **29.9%** |
| `biden_full_international` (Tier 2b, **target revised**) | −$700.0B → **−$632.2B** | −$353.7B | −$353.7B | 49.5% → **44.1%** |
| `repeal_ev_credits` (Tier 2b, **target revised**) | −$200.0B → **−$182.3B** | −$228.4B | −$228.4B | 14.2% → **25.3%** |
| `trump_universal_10` (Tier 2b, **target revised**) | −$2,000.0B → **−$2,171.1B** | −$1,258.5B | −$1,258.5B | 37.1% → **42.0%** |
| `auto_tariff_25` (Tier 2b, **target revised**) | −$100.0B → **−$386.2B** | −$182.2B | −$182.2B | 82.2% → **52.8%** |
| `reciprocal_tariffs` (Tier 2b, **target → a range**) | −$1,200.0B → **[−$1,800B, −$1,400B]**, anchor −$1,500B | −$1,396.8B | −$1,396.8B | 16.4% → **6.9%** vs the anchor; $3.2B outside the nearer bound |
| ARP refundable credits (distributional) | — | 7.77pp | **3.72pp** | scored on CBO's own household universe |

- **PR #108: the death channel now knows what a realization-at-death proposal
  does not tax.** Six carve-outs transcribed from the Green Books' own text —
  spousal transfers, charitable bequests, the §121 residence exclusion, tangible
  personal property, a family-owned-business deferral, and the per-donor
  exclusion applied *after* the others — plus a semi-log rate response at death.
  Tier 1 fell **31.0% → 18.5% on this PR alone** and the capital-gains error mass
  **405.6 → 81.0**, from half the tier's mass to a sixth. **The Treasury row's
  0.2% is two errors cancelling and must never be quoted as accuracy**: the
  mechanism removes 87.2% of that row's death channel where the pre-registered
  hand path said 92.8%. Option 51 got **worse by design**, and that was
  registered in advance — its 8.4% had been bought by taxing charitable bequests
  and small decedents' housing gains that no such regime reaches.
- **PR #104: the distributional engine gained CBO's household universe**,
  size-adjusted household income before transfers and taxes with quintiles
  containing equal numbers of *people*, and each benchmark is now registered on
  the universe **its source ranks**, with the surfaces reporting the universe
  **scored**. ARP **7.77pp → 3.72pp**; six of the seven tables unmoved to the
  hundredth. Two findings: **3 of the 7 fall back `household→tax_unit`** because
  `TCJAExtensionPolicy` and the corporate policy have no microsim path — so the
  two *circular* rows are visibly scored on a population CBO does not use — and a
  per-household **dollar column was wrong by a factor of three** and invisible to
  every gate, because the error metric scores shares.
- **PR #105: Option 56's excess share now knows what year it is.** 24.0% →
  **13.1%**, from CBO's own chained-CPI indexation rather than a fitted
  parameter; the pre-registered 5%/yr escape hatch that would have landed the row
  at 0.6% was declared in advance and **not taken**. What is left: a **base
  omission** (CBO caps premiums *and* FSA/HRA/HSA contributions) and an
  **unsourced behavioural offset whose sign convention is the reverse of
  `TaxPolicy`'s**, both named and neither tuned.
- **PR #106: statutory §55(d)(2) transcribed from eleven Revenue Procedures.**
  No benchmark moved, by design. A threshold reform stops scoring exactly zero
  (a −$200,000 MFJ change is now +$300.1B over ten years where every value used
  to return 0.0), and the module can represent P.L. 119-21's design as distinct
  from a naive TCJA extension. Finding worth keeping: two schedule rows were 20%
  wrong and it never showed, because both benchmarks sit on anchors.
- **PR #109: Part D's three federal channels — and the reconstruction rows got
  worse.** Direct subsidy 0.37269, reinsurance 0.10470, low-income subsidy
  0.29864, federal total 0.77603 against the 2023 aggregate's 0.7626; a
  negotiation ladder reproducing all three published CMS cycles to within 2.1%;
  a RAND coverage base. The two pre-registered mechanisms landed within $3B of
  the pre-registered figure, and then the lane's **own** ladder condemned an
  unsourced $220B Part D gross-spending constant the reference-pricing leg also
  reads — CMS's own sentence puts the total at $281B. **The alternative was to
  keep an unsourced number because it flattered the prediction.** Presets moved
  by design, with a Decision 6 caption in the same PR: negotiation −$371.5B →
  **−$33.5B**, reference pricing −$746.2B → **−$801.0B**, comprehensive −$573.5B
  → **−$150.5B**, insulin unchanged.
- **PR #107: thirteen targets onto their documents, and no modelling change at
  all.** Every `model_10yr_billions` byte-identical, every LOO derivation
  unchanged, no constant retuned, no threshold touched. Two of the thirteen were
  not merely unsourced but the wrong *kind* of number: the auto tariff's −$100B
  was a **per-year** claim in a ten-year column, and the reciprocal-tariff target
  was **Tax Foundation's dynamic score in a conventional column** — a tier error
  no rescaling would have found, now the second **range** revision. **Six of the
  thirteen got worse**, which is the shape a correct provenance pass has. Four
  more benchmarks were examined and deliberately left; `line_item_differs` went
  13 → **5**, and all five carry a written verdict.
- **PR #110: the Tier 1 CI gate re-derived by the workflow's own rule** after the
  death channel halved the tier — ceiling `ceil(18.0 × 1.25) = 23` rounded up to
  **25**, floor `21 − 1 = **20**`, a tightening on both.

**Every Wave 4 module keeps `reported` as its app default under Decision 1.** The
shipped numbers that moved are the three drug-pricing presets, by design; the
insulin preset's *description string* was also corrected, having still quoted the
−$15B target PR #90 superseded.

### Modelling Wave 3 — international overlap, net tariffs, credits from CPS microdata, five targets onto their documents (2026-09-02)

Wave 3 of [`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md)
completes the plan: three modelling lanes on disjoint files, a target-provenance
lane alongside them, and the coordinator's gate re-derivation. Every lane
pre-registered its expected movement in `planning/lanes/` **before** touching
code; §5.3 of the plan carries the outturn, the five findings and the three
missed pre-registrations. PRs **#98** (L9 international), **#99** (L8 tariffs),
**#100** (target provenance), **#101** (L3 credits), **#102** (CI gate).

**Validation tiers moved, and three of the four changed population — so the
like-for-like readings are printed beside them:**

| Tier | Before | After |
|---|---|---|
| Out-of-sample, pre-registered | 25 @ 31.3% / 14.1% median / 13 within 15 / 18 within 25 | **26 @ 31.0% / 15.1% / 13 / 19** |
| Calibrated, fitted | 30 @ 2.2%, 30/30 within 15 | **28 @ 2.0%, 28/28** — or **29 @ 4.3%, 28/29** with the revised row held in place |
| Unfitted module reconstructions | 24 @ 72.1% / 40.0% median | **26 @ 61.8% / 38.0%** (**63.6%** over the pre-L8 24 rows) |
| — sectoral presets | 12 @ 104.8% / 40.0% median | **14 @ 81.0% / 38.0%** (**87.8% / 32.3%** over the 12) |
| — 8 P.L. 119-21 line items | 35.8% | **unchanged** |
| — 3 capital-gains scenarios | 39.6% | **unchanged** |
| Calibrated, leave-one-out | 17 derivable @ 32.3% / 19.2% median / 8 within 15 | **18 derivable @ 28.4% / 16.5% / 9** (**29.5%** over the 17) |
| — `Credits` | 45.1% | **20.5%** |
| — `Expenditures` | 4 cases @ 28.8% | **5 cases @ 30.2%** |
| Not cross-validatable | 5 | **4** — `eliminate_salt` left the excluded set and re-entered the derivable one |
| Distributional (7 tables) | 0.00–5.86pp | **0.00–7.77pp** (ARP 4.76 → **7.77**) |
| Scorecard rows | 79 (72 published) | **80 (73 published)** |
| `revised_target_entries` | 2 | **3** |
| CBO Options battery | 14 alternatives / 11 options / 65 excluded / 3 leakage | **15 / 12 / 64 / 2** |
| Tier 1 CI gate | `--max-mean-error 40 --min-within-25pct 17` | **`40 / 18`** |

**Per-case, the rows that moved:**

| Row | Official | Before | After | Error |
|---|--:|--:|--:|--:|
| `cbo_opt56_employer_health_income_only` (Tier 1, **new**) | −$697.0B | — | **−$529.9B** | — → **24.0%** |
| `fdii_repeal` (Tier 2b) | −$200.0B | −$170.0B | **−$110.7B** | 15.0% → **44.65%** |
| `biden_full_international` (Tier 2b) | −$700.0B | −$413.0B | **−$353.7B** | 41.0% → **49.47%** |
| `trump_universal_10` (fitted → Tier 2b) | −$2,000.0B | −$2,021.6B | **−$1,258.5B** | 1.1% → **37.1%** |
| `trump_china_60` (fitted → Tier 2b) | −$500.0B | −$531.1B | **−$278.4B** | 6.2% → **44.3%** |
| `auto_tariff_25` (Tier 2b) | −$100.0B | −$252.3B | **−$182.2B** | 152.3% → **82.2%** |
| `steel_tariff_25` (Tier 2b) | −$60.0B | −$103.9B | **−$52.9B** | 73.2% → **11.9%** |
| `reciprocal_tariffs` (Tier 2b) | −$1,200.0B | −$2,736.0B | **−$1,396.8B** | 128.0% → **16.4%** |
| `biden_ctc_2021` (LOO) | +$1,600.0B | +$574.1B | **+$1,528.5B** | −64.1% → **−4.5%** |
| `ctc_extension` (LOO) | +$600.0B | +$432.0B | **+$714.2B** | −28.0% → **+19.0%** |
| `biden_eitc_childless` (LOO) | +$178.0B | +$101.2B | **+$110.4B** | −43.1% → **−38.0%** |
| `eliminate_salt` (LOO, **readmitted**) | −$1,200.0B | *excluded* | **−$1,077.9B** | — → **+10.2%** |
| `repeal_salt_cap` (LOO) | +$1,100.0B | +$1,144.0B | **+$777.0B** | +4.0% → **−29.4%** |
| ARP refundable credits (distributional) | — | 4.76pp | **7.77pp** | worse, and the more correct configuration |

- **L9 (PR #98): the double count the plan named does not exist.** The module's
  UTPR reads profits of foreign-parented groups and its GILTI reads US-parented
  CFC income, so the new `_estimate_base_overlap()` term nets **exactly zero**
  for every shipped factory. What it establishes instead is algebra: with an 80%
  foreign tax credit, a per-country GILTI at 21% claims more than a 15% top-up in
  every jurisdiction, so a policy carrying both raises the larger, never the sum —
  and at 2026's statutory 13.125% the shared-claim share is 0.9916, not 1, so a
  constant would have got one case right and the other wrong. The **FDII
  identity** replaced a flat $20B/yr with Treasury OTA's published $130,230M
  cost, moving the row toward the document and away from a target 54% above it;
  both regressions were pre-registered and landed to two decimal places. The
  package's real residual is a **level**: a $15B UTPR against Treasury's own
  $136,313M row and JCT's implied $133.9B.
- **L8 (PR #99): tariff scores are net, not gross, and every shipped preset
  moved.** `estimate_static_revenue_effect` had no income-and-payroll offset at
  all. It now subtracts duty avoidance, the ~25% offset CBO/JCT/Treasury apply to
  any indirect tax, and the receipts lost to retaliation, on Census 2024 levels,
  a tax-inclusive rate and a border pass-through frozen at 1.00. **The five
  presets moved 28–49%**, with a caption computed from the scored result shipping
  in the same PR under owner Decision 6. Two fitted coverage constants were
  re-derived or deleted, so no `TRADE_BASELINE` constant is fitted to any target
  and both Trump rows left the fitted tier. The lane also found and fixed a **sign
  defect**: `estimate_behavioral_offset` returned an unsigned positive number, so
  a 5pp tariff *cut* on a $1,000B base scored $711B of deficit against a $553B
  gross revenue loss; signed, the same cut scores $394B. No shipped preset moves
  on that fix — all five are increases.
- **L3 (PR #101): credits are computed per unit over CPS ASEC tax units.** Two
  statutory parameter sets run through `MicroTaxCalculator` and differenced on
  final liability, in place of `Δcredit × units × participation`. The largest
  single correction is a **counterfactual**, not a parameter: IRC §24's $2,000
  reverts to $1,000 after 2025, so a window opening in 2025 is scored against
  current law for one year and the pre-TCJA regime for nine — $883B against a
  fixed baseline, **$1,528B** against the one the statute specifies. Three dead
  levers now have readers, and the engine's EITC qualifying-child count moved
  from the CTC's under-17 column to IRC §32(c)(3)'s definition (**79.7M against
  65.0M**). Per owner **Decision 4** the raw 148 MB March 2024 ASEC archive is
  fetched by `scripts/fetch_cps_asec.py` (SHA-256 verified) into a cache outside
  the repository and never vendored; five dependent age bands were added and
  every pre-existing column comes back byte-identical, with the SOI ratios
  (119% / 81%) unmoved. Per **Decision 5** the three tautological credit
  benchmarks carry a per-case declaration. **The ARP distributional benchmark got
  worse, 4.76pp → 7.77pp**, and that is the finding: the old figure ranked one of
  three components by IRS return counts and the other two by CPS tax units, and
  the two universes were partly cancelling. Scored consistently the quintile
  dollar levels move from about a third of CBO's to close to them and the bundle
  totals $485B, within 10% of the three provisions' actual cost, while the share
  error grows because the model's bottom quintile is 38.2M tax units against
  CBO's ~26M households.
- **PR #100: five targets, five judgements, one modelling change.** **CBO Option
  56 promoted into Tier 1** at −$529.9B against −$697.0B (24.0%) — a leakage
  exclusion is not permanent, and L6 had removed the fitted annual its only path
  ran through; only CBO's third alternative is scored, because 56.3 and 56.6 need
  a payroll base the module does not have. **Pillar Two re-benchmarked as a
  published range**, [−$102.6B, +$56.5B] from JCX-22-23 Table 2, with the model
  **inside** it at distance $0.0B — the ledger gained `is_range`, `contains()`
  and `distance_to_range()`, and the scorecard and API gained
  `published_range_low_billions` / `..._high_billions` / `within_published_range`
  / `distance_to_published_range_billions`. **The leaked SALT constant replaced by
  its computation**: `annual_cost_no_cap = 120.0` was exactly the `eliminate_salt`
  target over ten and is now **$89.55B** from IRS SOI Table 2.1 priced at the
  statutory schedule, checked by the identical computation on the *limited* column
  returning $25.0B against the record's own 25.0. **The estate target examined and
  deliberately not moved**, under a new `EXAMINED_NOT_REVISED` state, because
  JCT's −$429.6B totals a ten-section bill the module does not construct. **The
  Treasury FY2022 combined-row reading confirmed**, not superseded.
- **PR #102: the Tier 1 CI gate re-derived by the workflow's own rule** after the
  battery grew — ceiling `ceil(31.0 × 1.25) = 39 → 40`, unchanged; floor
  `19 − 1 = 18`, a tightening from 17.
- **Nothing else a user sees changed.** Every Wave 3 module keeps `reported` as
  its app default under owner Decision 1 (credits: 0.0% reported against 20.5%
  derived — read with Decision 5 in hand, since the fitted annuals *are* their
  targets over ten). No target moved from a modelling branch, no CI threshold was
  touched by a lane, no per-benchmark constant was added, and two were deleted.

### Modelling Wave 2 — estate distribution, tax-expenditure units, capital gains (2026-09-02)

Wave 2 of [`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md),
three lanes on disjoint files. Every lane pre-registered its expected movement in
`planning/lanes/` **before** touching code; §5.2 of the plan carries the outturn,
the four findings and the three missed bands. PRs **#93** (L4 estate), **#94**
(L6 tax expenditures), **#95** (L1 capital gains).

**Validation tiers moved. Report them separately, as always:**

| Tier | Before | After |
|---|---|---|
| Out-of-sample, pre-registered (n=25) | 34.4% / 16.1% median / 12 within 15 / 16 within 25 | **31.3% / 14.1% / 13 / 18** |
| Calibrated, fitted | 33 @ 2.8%, 32/33 within 15 | **30 @ 2.2%, 30/30** — or **31 @ 4.2%, 30/31** with the revised row held in place |
| Unfitted module reconstructions | 21 @ 76.7% / 41.0% median | **24 @ 72.1% / 40.0%** |
| — 12 sectoral presets | 104.8% / 40.0% median | **unchanged** |
| — 8 P.L. 119-21 line items | 35.8% | **unchanged** |
| — 3 capital-gains scenarios | *(in the fitted tier)* | **39.6%** |
| Calibrated, leave-one-out | 18 derivable @ 58.7% / 32.5% median / 6 within 15 | **17 derivable @ 32.3% / 19.2% / 8** |
| — `CapitalGains` | 171.2% | **39.6%** |
| — `Estate` | 25.8% | **10.4%** |
| — `Expenditures` | 5 cases @ 39.4% | **4 cases @ 28.8%** |
| Not cross-validatable | 4 | **5** (`eliminate_salt` joined) |
| Distributional (7 tables) | 0.00–5.86pp | **unchanged** |
| Tier 1 error mass | 859.5 | **781.8** (capital gains 479.4 → **405.6**) |

**Per-case, the rows that moved:**

| Row | Official | Before | After | Error |
|---|--:|--:|--:|--:|
| `cbo_opt51_gains_at_death` (Tier 1) | −$536.1B | −$83.7B | **−$581.2B** | 84.4% → **8.4%** |
| `cbo_opt47_ltcg_qdiv_2pp` (Tier 1) | −$103.3B | −$205.7B | **−$57.1B** | 99.1% → **44.8%** |
| `biden_capital_gains_39` (Tier 1) | −$288.6B | −$699.4B | −$678.1B | 142.3% → **134.9%** |
| `treasury_capgains_39_plus_stepup_elim` (Tier 1) | −$322.0B | −$816.6B | **−$1,022.3B** | 153.6% → **217.5%** |
| `cbo_opt45_top4_brackets_2pp` (Tier 1) | −$569.5B | −$716.4B | −$671.6B | 25.8% → **17.9%** |
| `illustrative_1pp_all` (Tier 1) | −$960.0B | −$935.4B | −$920.3B | 2.6% → 4.1% |
| `cbo_opt45_all_rates_1pp` (Tier 1) | −$1,185.3B | −$935.4B | −$920.3B | 21.1% → 22.4% |
| `biden_high_income_tax` (Tier 1) | −$252.0B | −$284.5B | −$216.5B | 12.9% → 14.1% |
| `cbo_2pp_all_brackets` (LOO) | −$70.0B | −$154.3B | **−$79.8B** | −120.5% → **−14.0%** |
| `pwbm_39_with_stepup` (LOO) | +$33.0B | −$89.3B | **+$23.6B** | −370.5% → **−28.4%**, sign restored |
| `pwbm_39_no_stepup` (LOO) | −$113.0B | −$138.6B | −$26.6B | −22.6% → **+76.5%** |
| `biden_estate_reform` (LOO) | −$450.0B | −$244.9B | **−$457.2B** | +45.6% → **−1.6%** |
| `extend_tcja_exemption` (LOO) | +$167.0B | +$176.9B | +$199.0B | +6.0% → **+19.2%** |
| `cap_employer_health` (LOO) | −$450.0B | −$11.5B | −$30.5B | +97.4% → **+93.2%** |
| `cap_charitable` (LOO) | −$200.0B | −$168.5B | −$173.8B | +15.7% → **+13.1%** |
| `eliminate_salt` (LOO) | −$1,200.0B | −$300.9B | −$1,444.4B | +74.9% → **excluded** (−10.9% against the published −$1,621.0B) |

- **L1 (PR #95) found a fifth defect under the plan's four, and it was a unit
  error.** Realization elasticities were applied as **net-of-tax-rate**
  elasticities where CRS R48562 defines them on the **tax rate** (semi-log,
  `R = B·exp(−b·t)`, so `ε = b·t`), which made the frozen 0.8 an effective
  **0.25**. Dowd–McClelland–Muthitacharoen's 0.72 at CRS's 22% reference rate
  gives **b = 3.273** against **JCT's own 3.1** and a revenue-maximizing rate of
  30.6% — so 43.4% sits past the peak and the model reproduces PWBM's
  revenue-*loss* finding with no multiplier at all. The 5.3× lock-in multiplier,
  the residual-avoidance multiplier and `fiscal_model/validation/scenarios.py`'s three
  per-case tuples are **deleted**. The base is now IRS SOI Table 3.5's
  bracket-priced income ($1,107.7B in five buckets, not $1,368B at a blended
  15.5%); lock-in is a derived **1.44×** price wedge from an accrued-gains stock;
  gains at death are **$196.2B in 2025 growing 5.8%/yr** across five estate-size
  classes, not a flat $54B/yr. **Tailor's capital-gains form loses its lock-in
  slider**, its short/long-run elasticity pair, its transition slider and its
  gains-at-death input, and gains persistent/transitory elasticity inputs; its
  scored outputs move (a +2pp all-brackets change goes −$219.2B → −$56.4B). No
  preset moved. What is left undone is the **death channel's behavioural
  response** — no spousal or charitable carve-out, no §121 residence exclusion,
  no family-business deferral — which is the entire residual on the two Treasury
  rows, and the realizations base is still not projected across the window.
- **L4 (PR #93) replaced an estate blend that was *exactly invariant* in the
  exemption.** For any `E ≤ $6.4M` the old machinery's count × average product
  was constant, so lowering the exemption derived **zero** revenue — and the app
  scored "cut the estate exemption to $3.5M" as free. A Pareto size distribution
  of the estate tax base (α = **1.73843**, pooled from seven local estimates
  inside IRS SOI Estate Tax Statistics Table 1 for filing years 2010, 2013 and
  2024) replaces eight fitted constants, anchored on SOI's own FY2024 row and
  lagged one year because a Form 706 is filed the year after death (IRC
  §6075(a)). `create_estate_exemption_change(3.5e6)` now returns **+$35.4B/yr**.
  The extension row got *worse* (+6.0% → +19.2%) because its old 6% was a
  four-times-too-high level cancelling against a zero exemption response, and
  because the object that grows is the distribution rather than revenue. The
  **growth rate is unresolved**: SOI-fitted 6.81%/yr reproduces history but
  projects to figures no published estate estimate supports, so the module ships
  nominal GDP growth (3.82%) and over-states historical collections by 109% on
  2009 decedents; the choice is pinned by a test. Portability/DSUE and the
  graduated rate schedule remain unmodelled, and
  `create_warren_estate_proposal`'s fitted −$2,600B derives at **−$663.6B**
  because PWBM's figure scores a package with a separate wealth tax.
- **L6 (PR #94) made every cap declare its unit, and the leakage guard fired.**
  `CapUnit` distinguishes `BASE_DOLLARS`, `BENEFIT_RATE` and `BENEFIT_DOLLARS`,
  and each expenditure gained a benefit distribution by AGI class from IRS SOI
  Table 2.1 (`jct.gov` returns HTTP 403 to this environment on every URL; SOI is
  the administrative source under JCT's own tables and separates *total* from
  *limited* SALT). Making `eliminate` read `annual_cost_no_cap = 120.0` then
  tripped `loo.py`'s **untouched** leakage guard, because $120.0B is exactly the
  carried −$1,200B target over ten: the case is now not cross-validatable, and
  **part of the LOO improvement is that case leaving the denominator** — 31.7%
  like-for-like over 18 against the printed 32.3% over 17. SOI × statute puts the
  uncapped SALT deduction at **$89.6B/yr**, 25% below the record's $120.0B, while
  reproducing the *capped* $25.0B to a tenth of a percent. `cap_employer_health`
  moved only 4pp because **a $50,000 premium cap is above the entire
  distribution** (CBO's own 75th-percentile family premium is $31,300; the
  carried −$450B corresponds to a cap near **$26,400**) — a miss pre-registered
  before the code was written. **CBO Option 56 is now scorable**: +2.5% in its
  own first year, −12.8% with a year-indexed excess share; not yet promoted.
- **The three capital-gains scenarios left the fitted tier**, because deleting
  the per-case tuples removed the only constants ever fitted to them, so
  `calibrated_to_target` is now `False` and the runner says so. The fitted mean
  *fell* 2.8% → 2.2% while nothing regressed — those rows were what the tier had
  been carrying, and left in place they would have raised it to 6.2%. That is
  **composition, not accuracy**; read it next to the reconstruction tier or not
  at all. `run_loo.py --donor-matrix` now prints three identical rows: there is
  no donor left to be an answer key.
- **Every Wave 2 module keeps `reported` as the app default** under owner
  Decision 1 (estate 0.0% reported against 19.2% / −1.6% / +34.7% derived;
  expenditures 4.2% reported against 26.0% derived), so **no shipped preset
  moved**. `check_readiness.py`'s `holdout_protocol` check went PASS → **WARN**
  rather than FAIL: `pwbm_39_with_stepup` is a locked holdout id that now rates
  Poor with the direction right, and the repository's existing rule — a Poor
  entry carrying a documented `known_limitations` note on a benchmark the module
  is *not* fitted to is a warning — now applies to the holdout check on the same
  terms. The entry stays in the battery. Re-locking the protocol instead is an
  open owner decision, listed with five others in §6.1 of the plan.

### Tier 1 CI gate tightened to 40 / 17 (2026-09-02)

PR **#96**. The out-of-sample gate's own rule — ceiling = `ceil(mean × 1.25)`
rounded up to the nearest 5, floor = the current count within 25% minus one —
derives **40 / 17** from the post-Wave-2 battery (25 cases, 31.3% mean, 18 within
25%), against the **45 / 15** the workflow carried after Wave 1. A tightening,
which the rule says needs no reason. The derivation is recorded in the workflow
comment beside the earlier ones, and the places that quote the command now match.

### Tier-2 target revisions, and a supersede rule for the calibrated tier (2026-09-02)

PR **#90**. Two modelling lanes had referred *target* problems out of Wave 1:
L5 (`amt.py`) found its structural path landing about 1.8× closer to the document
than its fitted constant but could only say so, because the carried target
disagreed with the document; L7 (`pharma.py`) fixed an incidence bug and was
rewarded with a *worse* percentage, because its benchmark pointed the opposite
way. **No modelling change**: no constant retuned, no mechanism altered, no CI
threshold touched.

The calibrated tier had no supersede rule, so this adds the smallest mirror of
`preregistered.py`'s — `fiscal_model/validation/target_revisions.py`. The old
figure stays as a row marked `superseded_by`; the new row carries document,
table, row, page, date and a reason; `target_revision_problems()` fails if the
ledger and the registries the app reads ever disagree. Ledger entry and first
scoring are separate commits, so "the target moved before the model was allowed
to see it" is checkable from `git log`.

| Benchmark | Was | Is | Document |
|---|--:|--:|---|
| `extend_tcja_amt` | $450.0B | **$1,357.1B** | CRS **R48286** Table 1 (transcribing CBO 60114/60271) — "Increased Alternative Minimum Tax Exemption", FY2025–FY2034. The adjacent five-year column prints $466.2B, so $450B was 3.5% from the five-year cost and 66.8% from the ten-year one: a five-year figure in a ten-year column. Corroborated by JCT **JCX-35-25** at $1,362.810B (0.4% away) for P.L. 119-21's AMT provision. |
| `universal_insulin_cap` | −$15.0B (a saving) | **+$11.4B (a cost)** | CBO pub. **57957** (H.R. 6833), table p. 1 — outlays 6,566, revenues −4,793, FY2022–2031. A $35 monthly cap is a *cost-sharing* cap: it moves liability onto the plan and onto the federal subsidy for it. |
| `repeal_individual_amt` | $450.0B | **not moved** | Nothing to move it to — see below. |

**The tiers moved; report them separately, as always.**

| Tier | Before this PR | After |
|---|---|---|
| Out-of-sample, pre-registered (n=25) | 34.4% / 16.1% median / 12 within 15 / 16 within 25 | **unchanged** |
| Calibrated, fitted | 34 @ 2.7%, 33/34 within 15 | **33 @ 2.8%, 32/33** — or **34 @ 4.7%, 32/34** held in place |
| Unfitted module reconstructions | 20 @ 82.6% / 43.1% median | **21 @ 76.7% / 41.0%** |
| — 12 sectoral presets | 113.8% / 57.1% median | **104.8% / 40.0%** |
| Calibrated, leave-one-out | 18 @ 61.7% / 35.6% median | **18 @ 58.7% / 32.5%** |
| Calibrated provenance | 17 `line_item` / 15 `differs` / 15 `secondhand` / 7 `model_estimate` | **19 / 13 / 15 / 7** |
| Sectoral rows disagreeing with their target on **sign** | 1 | **0** |

- **A revised row leaves the fitted tier, and the summary says so.** A constant
  fitted to a superseded figure is not fitted to its replacement, so
  `scorecard.py` derives `calibrated_to_target` from the ledger and
  `extend_tcja_amt` reports among the unfitted reconstructions, where a miss is a
  finding rather than a regression. `ScorecardSummary.revised_target_entries`
  (= **2**) is on the scorecard and on `/validation/scorecard`, so the move can
  never be silent. **Quote "33 at 2.8%" only next to the statement that a 34th
  row moved out**, and never retune the constant to close the 66.8% — that is the
  move a provenance pass is forbidden to make.
- **The LOO fall is a target moving, not a model.** `extend_tcja_amt`'s held-out
  derivation is **unchanged at $855.3B**; its error against the corrected row is
  −37.0% instead of +90.1%, taking the AMT module 100.5% → 73.9% and the suite
  61.7% → 58.7%. No donor-matrix entry moved.
- **`KNOWN_TARGET_SIGN_INVERSIONS` is now an empty set**, and the emptiness is
  the assertion: no scorecard row disagrees with its own target about what a
  policy does.
- **`AMT_APP_MODE` and `AMT_SCORECARD_MODE` stay `reported`.** Across the three
  AMT benchmarks reported means **22.3%** against derived's **54.2%**, which is
  owner Decision 1's own rule, so **no shipped number changes**. Read past the
  mean: both rows on which derived loses are targets a constant was fitted to, so their
  ~0% is bookkeeping — and the one AMT benchmark no constant was fitted to is the
  one derived wins, 37.0% against 66.8%.
- **`repeal_individual_amt` keeps an unsourced, internally incoherent target.**
  No published post-2025 repeal score exists at JCT, CBO or TPC. TPC T25-0049's
  $948.9B is deliberately not adopted: it is a baseline projection rather than a
  scored repeal, *and* it is `amt.py`'s own input, so adopting it would
  manufacture a 0% row out of the leakage `loo.py` guards against. Closing it
  needs a published score or an owner decision to re-register `holdout.py`'s
  locked `revenue-scorecard-post-lock-2026-05-02` protocol — which has no
  re-registration path. `check_readiness.py --strict` is unchanged from the base
  commit.
- **Two user-facing labels moved with their targets** (slugs unchanged, so no
  share link breaks): `⚖️ AMT: Extend TCJA Relief ($450B)` → `($1.36T)`, and
  `💊 Universal Insulin Cap (-$15B)` → `($11B)`. `/validation/scorecard` and the
  Validation tab now carry `target_revision_id`, `superseded_10yr_billions`,
  `target_revision_reason` per entry and a "Target moved from" column.

### Tier 1 CI gate tightened to 45 / 15 (2026-09-02)

PR **#91**. The out-of-sample gate's own rule — ceiling = `ceil(mean × 1.25)`
rounded up to the nearest 5, floor = the current count within 25% minus one —
derives **45 / 15** from the post-Wave-1 battery (25 cases, 34.4% mean, 16 within
25%), against the **55 / 13** the workflow carried. Both are tightenings, which
the rule says need no reason. The derivation is recorded in the workflow comment
beside the earlier ones, and the places that quote the command now match.

### Modelling Wave 1 — spend-out, AMT, pharma incidence (2026-09-02)

Wave 1 of [`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md),
three lanes on disjoint files plus a follow-up, with the owner's six §6 decisions
recorded first. Every lane pre-registered its expected movement in
`planning/lanes/` **before** touching code; §5.1 of the plan carries the outturn
and the three findings. PRs **#83** (decisions), **#85** (L2 spend-out),
**#86** (L5 AMT), **#87** (L7 pharma), **#88** (IIJA authorization path + app
spend-out).

**Validation tiers moved. Report them separately, as always:**

| Tier | n | Before | After |
|---|--:|---|---|
| Out-of-sample, pre-registered | 25 | 52.6% mean / 21.1% median / 8 within 15 / 14 within 25 | **34.4% / 16.1% / 12 / 16** |
| Calibrated, fitted | 34 | 2.7% / 33 within 15 | **unchanged** |
| Unfitted module reconstructions | 20 | 250.8% / 43.1% median | **82.6% / 43.1%** |
| — 12 sectoral presets | 12 | 394.1% / 57.1% median | **113.8% / 57.1%** |
| — 8 P.L. 119-21 line items | 8 | 35.8% | **unchanged** |
| Calibrated, leave-one-out | 18 | 59.3% / 35.6% median / 6 within 15 | **61.7% / 35.6% / 6** |
| Distributional | 7 | 0.00–5.86pp | **unchanged** |

*Two of these Tier 2 figures moved again the same day, in the target-revision
entry above; the numbers here are Wave 1's outturn, not the current ones.*

- **Budget authority and outlays are now distinct quantities (L2).**
  `SpendingPolicy` no longer books a funding level straight into outlays;
  `outlays_t = Σ_k s_k · BA_{t−k}`, with `s` an account-class profile fitted by
  non-negative least squares on the 14 CBO options that publish both an
  authority row and an outlays row **and are not scored by the battery**. The
  five scored options never donate. Class assignment is a classification from
  the account type each program funds, never a fit. **Finding:** owner Decision
  2 named OMB Circular A-11 §32 as the primary source; A-11 §32 is personnel
  compensation and A-11 publishes **no** outlay-rate table in any section, so
  the decision's own fallback governed and the CBO donor options shipped as
  primary. CBO's account-level rates (publications 61913, 62256) are the open
  cross-check, blocked by cbo.gov 403s.
- **IIJA is scored on the schedule its source states (#88).** The shape input
  was superseded under the manifest's own rule — a **new row**, never an edit —
  in two commits, entry before scoring. `iija_2021_discretionary.v1` stays on
  the record (+$1,894B, 356%; +$1,621B, 290.2% after spend-out); `.v2` carries
  CBO's own authorization path and scores **+$340.0B against an unchanged
  +$415.4B target, 18.2%**. What remains is a window mismatch: $92.6B of the
  path's outlays fall in FY2022-2024, before the model's FY2025-2034 window
  opens. Earlier docs saying IIJA "is kept at 356% deliberately, as the sharpest
  evidence for the missing spend-out model" are now history on both halves.
- **The Fiscal Responsibility Act row got worse, as pre-registered** (5.8% →
  12.2%). The old figure was two errors cancelling; a correct spend-out removes
  one and leaves the other, so the total error rises while the path gets more
  right.
- **AMT gained a live exemption branch and a published year-indexed path (L5).**
  The exemption-change branch had been dead code, so no exemption change had
  ever been scored. The path is TPC Table T25-0049, transcribed to
  `fiscal_model/data_files/amt/`. **Finding:** the plan's "missing 2026 ramp"
  hypothesis was **wrong** — T25-0049 shows a *cliff* (0.2M → 7.6M AMT payers,
  2025 → 2026) and then *growth* ($71.6B → $124.2B by 2035), so the flat
  ~$73B/yr was the window's early-year level and indexing it **raises** the
  score. Both AMT LOO rows moved away from their carried $450B targets (+73.2%
  → +90.1%, +86.0% → +110.9%) while the extension moved *toward* the published
  line item ($1,357.1B: −66.8% fitted → **−37.0%** derived). **App default stays
  `reported`**; nothing a user sees changed. `docs/VALIDATION_NOTES.md` §6 was
  corrected rather than deleted.
- **Drug pricing now scores federal incidence (L7).** A $35 insulin cap is a
  cost-sharing cap, so the federal budget picks up only its share of the
  liability shift; and international reference pricing is scored on a net-price,
  brand-only, federal-share basis (US unbranded generics are *cheaper* than the
  OECD comparison and cannot contribute savings). Every input is transcribed
  with document, page and URL to
  `fiscal_model/data_files/pharma/drug_pricing_incidence.csv`. No parameter was
  fitted to any of the three pharma benchmarks. **Still unrepaired:** RAND's
  index is computed on presentations sold in both markets and the module applies
  it to all brand spending; no utilisation, launch-delay or availability
  response is modelled on either row.

**Shipped preset numbers moved.** No preset label and no `CBO_SCORE_MAP` entry
changed — labels carry the official score or an annual funding level, not the
model's ten-year total.

| Preset | Before | After |
|---|--:|--:|
| 💊 Universal Insulin Cap | −$445.3B | **+$7.0B** |
| 💊 International Reference Pricing | −$1,387.9B | **−$746.2B** |
| 💊 Comprehensive Drug Reform | −$1,025.8B | **−$573.5B** |
| 💊 Expand Drug Negotiation | −$371.5B | unchanged |

The insulin cap now reads as a deficit *increase*, which is what CBO scores for
the same policy (publication 57957, +$11.4B); the carried −$15B benchmark is the
thing still pointing the wrong way.

**Every spending program's 10-year outlays now follow a spend-out profile.** The
label still quotes the annual funding level, which is budget authority and is
unchanged; only the ten-year outlay total moved. Each score renders one line
naming its profile and its outlay/authority ratio, computed from the scored
result. `immediate` stays reachable under Economic parameters and is the default
for nothing.

| Program (Tailor) | Account class | 10-yr before | 10-yr after | outlay/authority |
|---|---|--:|--:|--:|
| Custom program | construction and capital | +$1,095.0B | **+$725.4B** | 0.663 |
| Infrastructure Investment ($100B/yr) | construction and capital | +$1,146.4B | **+$749.8B** | 0.654 |
| Defense Spending Increase (+10%) | operations and support | +$985.5B | **+$880.2B** | 0.893 |
| Universal Pre-K ($40B/yr) | grants and procurement | +$458.6B | **+$386.9B** | 0.844 |
| R&D Investment ($50B/yr) | grants and procurement | +$600.3B | **+$503.8B** | 0.839 |
| Discretionary Spending Cut (−$50B/yr) | operations and support | −$547.5B | **−$489.0B** | 0.893 |
| Disaster Relief ($30B one-time) | grants and procurement | +$30.0B | +$30.0B | 1.000 |
| Student Debt Forgiveness ($400B one-time) | benefit payments | +$400.0B | +$400.0B | 1.000 |
| Universal Childcare ($100B/yr) | grants and procurement | +$1,146.4B | **+$967.4B** | 0.844 |
| Medicare Buy-in Age 55+ ($50B/yr) | benefit payments | +$573.2B | **+$571.7B** | 0.997 |
| High-Speed Rail Program ($30B/yr) | construction and capital | +$328.5B | **+$217.6B** | 0.663 |

The two one-time programs are unchanged because their whole spend-out tail lands
inside the window — the timing moves, the total does not. Explore ships no
spending preset.

**Owner decisions recorded (#83).** All six of the plan's §6 questions were
answered on 2026-09-01: keep `reported` and `derived` modes; A-11 as the primary
spend-out source (superseded by finding 1 above, via the decision's own fallback
clause); freeze Dowd–McClelland–Muthitacharoen (2015) capital-gains elasticities;
fetch raw CPS ASEC by script rather than vendoring it; move the three
tautological credit benchmarks to documented exclusion; ship the tariff
gross→net change with its UI note.

**No yardstick was touched.** `preregistered.py`'s targets, `cold_holdout.py`,
`run_loo.py`, `loo.py`'s leakage guard, `tests/test_preregistration.py` and the
CI thresholds are all unchanged. The CI derivation rule now implies a ceiling of
45 and a floor of 15 against the workflow's current 55 and 13; both pass with
room and tightening them is left to whoever lands next. *(Done in PR #91, above.)*

### Documentation honesty sync (2026-09-01)

*Superseded on 2026-09-02 by the Wave 1 entry above: the tier figures below were
correct when written and are kept as the record of that change, not as current
numbers.*

- `docs/METHODOLOGY.md` now reports **four validation tiers separately** and
  states outright that there is no single "validated within X%" figure:
  out-of-sample pre-registered (25 cases, 52.6% mean / 21.1% median, 8/25 within
  15%, 14/25 within 25%), calibrated-and-fitted (34 at 2.7%), unfitted module
  reconstructions (20 at 250.8% mean / 43.1% median — 12 sectoral presets at
  394.1% plus 8 P.L. 119-21 line items at 35.8%), and calibrated leave-one-out
  (18 derivable at 59.3% mean / 35.6% median, 4 not cross-validatable). It
  previously carried a stale 23-case/43.4% Tier 1 and a "29 benchmarks ≈ 5%"
  Tier 2.
- **Step-up lock-in multiplier corrected.** METHODOLOGY printed `5.3×` as the
  current-law setting. The module default is **2.0**
  (`CapitalGainsPolicy.step_up_lock_in_multiplier`), and `5.3` is set only by
  the `pwbm_39_with_stepup` validation scenario, where it is fitted to reproduce
  PWBM's revenue loss. (Tests assert that scenario's value and the docs discuss
  it; those reference the same constant rather than adding uses of it.) The document now says which multiplier each
  published result was produced with, and records that the 5.3× is a known
  answer key (`run_loo.py --donor-matrix`), not a parameter.
- **Distributional claim replaced.** The two-line "vs. TPC TCJA analysis"
  summary is now the seven published CBO/JCT tables at 0.00-5.86pp, with the two
  circular ones (CBO 54796, CBO 60007) named as circular.
- **IRS SOI vintage.** METHODOLOGY contradicted itself on the tax-year basis; it
  now states that tax years 2021-2023 ship and production scoring runs on **tax
  year 2023**, and that tax-year (calendar) aggregates are carried into a
  fiscal-year window without conversion.
- `planning/MODELING_IMPROVEMENT.md` §2 error budget and §5 sequencing
  re-derived against the post-Phase-D/E battery; `planning/NEXT_STEPS.md` lost
  its "25+ policies validated within 15%" line.


### Ask assistant (May 2026)

- New **💬 Ask** tab (now the second top-level tab) and matching
  `POST /ask` + `POST /ask/stream` (Server-Sent Events) endpoints expose
  a citation-grounded Q&A assistant. Streams answers from Claude
  Sonnet 4.6 with tool access to the app's scoring engine, CBO baseline,
  validation scorecard, 49 preset policies, and 19 hand-curated
  authoritative snapshots covering CBO baseline, SSA Trustees, TCJA,
  capital gains, international tax, retirement-account taxation, IRA
  clean-energy credits, tariff scoring, JCT distributional methodology,
  fiscal multipliers, ETI literature, state/local fiscal interaction,
  debt sustainability, dynamic-scoring concepts, JCT tax expenditures,
  TPC TCJA distribution, PWBM TCJA dynamic, Yale Budget Lab tariffs,
  CBO long-term outlook, and a common-confusion FAQ.
- **Citation discipline is structural, not aspirational.** The model is
  required to emit `[^N]` footnote markers on every substantive claim.
  A post-processor cross-references each marker against the per-turn
  tool-call provenance log; unsupported markers are stripped and
  replaced with `[citation needed]`, surfacing as a defect to the
  reader.
- **Hard usage caps protect the deployer's API spend.** A sqlite-backed
  `assistant_events` ledger (also serves as the telemetry log)
  enforces a daily cost cap (`$5/day` default), per-session message
  cap (20), cool-down between messages (3s), and an
  `ASSISTANT_DISABLED` env-var kill switch. The same ledger is shared
  by the Streamlit tab and the FastAPI endpoints so a busy API caller
  cannot drain the UI budget.
- **Token-gated admin dashboard** (`💼 Admin` tab) shows today's spend
  vs. cap, KPIs (cache-hit ratio, error rate, avg cost/turn), the
  30-day daily-cost series, tool-usage frequency, and the recent-turn
  table — visible only when the URL has `?admin=<token>` matching
  `ASSISTANT_ADMIN_TOKEN`. Non-admins do not see the tab label.
- **Share-this-answer button.** Each assistant turn includes a 🔗 Share
  affordance that builds a URL containing the full Q+A+provenance as
  a gzip+base64 payload (no backend state). Recipients land on the Ask
  tab with the exact pair pre-rendered. SHARE_SCHEMA_VERSION makes
  future evolution graceful; MAX_DECODED_BYTES guards against
  decompression bombs.
- **Health/readiness wiring.** `/health` now carries an `assistant`
  component with three sub-signals (API key, knowledge corpus size,
  usage db reachability). The assistant is marked `required=False` in
  `/readiness` so a missing key on a CI runner or dev box reports as
  "degraded / warn" without blocking deploy. Older synthetic health
  payloads stay backward-compatible — the new check is skipped when
  the `assistant` key is absent.
- **Streamlit-Cloud secrets are auto-promoted to env vars** on first
  render. A Levenshtein-based typo detector surfaces near-miss key
  names (e.g., `ANTHROPHIC_API_KEY`) inline in the unavailable-key
  diagnostic. End users are never asked to enter an API key.
- **Latency tuning.** `DEFAULT_MAX_TOKENS` reduced from 1600 to 800.
  Follow-up question generation moved to a separate Streamlit rerun so
  it doesn't block answer finalization. Prompt cache pre-warms on a
  daemon thread at app boot so the first real turn skips the
  cache-creation tax. Typical turn: 5-7s, $0.01-$0.02.
- **Anti-spiral safeguards.** The agentic loop is capped at 4 tool
  iterations; on cap, a final tools-disabled call forces the model to
  write a real answer using whatever it has gathered. The system
  prompt explicitly budgets 2-3 tool calls per answer.
- **Dollar-sign KaTeX safety.** A post-processor escapes any unescaped
  `$` before a digit in rendered markdown so currency amounts never
  render as LaTeX math. The system prompt also instructs the model to
  emit `\$` directly.
- **Knowledge refresh script.** `scripts/refresh_knowledge.py` fetches
  any allowlisted authoritative URL through the same pipeline the
  runtime `fetch_url` tool uses (with `pdfplumber` for PDFs) and dumps
  a frontmatter'd stub for hand-summarization. Fails gracefully on
  bot-blocked domains (CBO, SSA) with a clear pointer to manual paste
  or live `web_search`.
- **Live smoke test.** `scripts/smoke_ask_assistant.py` runs three
  short questions through the real Anthropic API to verify the
  streaming tool-use loop, knowledge search, and citation discipline.
  ≈$0.04 per full run; supports `--only N` for single-scenario runs.
- 105 new tests across `tests/test_fiscal_assistant.py`,
  `tests/test_ask_api.py`, `tests/test_assistant_rate_limit.py`,
  `tests/test_assistant_admin.py`, `tests/test_assistant_share.py`,
  `tests/test_assistant_health.py`. All use mocked Anthropic clients;
  no API credit spent in CI.

### Operational readiness and CI telemetry

- `/health`, `/benchmarks`, `/summary`, and validation artifacts now expose
  flattened `issues` arrays with a shared status-issue shape for monitoring
  clients: `surface`, `severity`, `name`, `message`, and `details`.
- The Results Summary tab now renders a validation-evidence card beside each
  headline score, including calibrated category, benchmark count, observed
  error range, holdout status, and known caveats.
- CI smoke coverage now includes `scripts/check_streamlit_boot.py`, which
  starts the Streamlit app locally and verifies the calculator and
  classroom-mode routes serve the app shell.
- The FRED data layer now has a tracked bundled seed path between runtime cache
  and hardcoded fallback, so offline CI/deployments can build the baseline from
  a deterministic GDP seed instead of the IRS-ratio proxy.
- Bundled FRED seed data now carries a 120-day freshness contract, surfaces its
  age/max-age in health payloads, and degrades readiness when the seed ages out.
- Added `scripts/refresh_fred_seed.py` and a monthly `fred-seed-refresh`
  workflow so the tracked FRED seed is refreshed from live FRED with provenance
  and reviewed through a pull request before the 120-day window expires.
- The feasibility audit now emits a structured `model_pilot_assessment` with
  blockers/warnings and supports `--strict`, so implausible multi-model gaps
  stop the feasibility phase before UI expansion. The multi-model tab reuses
  the same assessment to flag pilot-quality blockers in the UI.
- PWBM-OLG is now excluded from the default multi-model pilot and kept behind
  `--include-experimental-pwbm` until its adapter clears the feasibility sanity
  bounds; the user-facing pilot defaults to the comparable CBO/TPC paths.
- The TPC microsim pilot now maps income-tax rate changes with thresholds to a
  taxable-income-above-threshold adjustment instead of collapsing every rate
  policy into a generic top-rate change.
- The model-pilot feasibility audit now uses the IRS-backed CBO-style scorer by
  default, with `--use-synthetic-cbo` retained for isolated diagnostics.
- The default TPC microsim pilot now applies SOI top-tail augmentation with
  metadata, reducing high-income threshold undercoverage while keeping
  `--no-top-tail-augmentation` available for CPS-only diagnostics.
- The experimental PWBM-OLG pilot now nets reform transitions against a
  no-reform OLG reference path and returns zero macro feedback when a policy
  does not map to an OLG parameter override, avoiding baseline transition drift
  being counted as a policy effect.
- The CPS microsim builder now emits explicit `investment_income` as interest,
  dividends, and capital gains, and the tracked `tax_microdata_2024.csv`
  artifact has been regenerated with that column.
- The release-readiness CLI now distinguishes real release blockers from
  expected offline data-environment warnings. `scripts/check_readiness.py
  --strict` still fails `not_ready` and non-environmental warnings, but it no
  longer blocks isolated CI runners solely because live FRED data or a warm
  FRED cache is unavailable.
- Validation and public-health scripts avoid `datetime.UTC` so the supported
  Python `3.10`-`3.13` matrix imports them consistently.

### API hardening

- Added opt-in API key auth via `X-API-Key` header, configured through the
  `FISCAL_API_KEYS` env var. Auth stays off by default so local launches and
  existing callers continue to work unchanged.
- Added a sliding-window rate limiter
  (`FISCAL_API_RATE_LIMIT_PER_MINUTE`, default 60; burst 20) keyed on API
  key label when auth is on and client IP otherwise. Returns `429` with
  `Retry-After: 60`.
- Every request now emits one structured JSON log line via the
  `fiscal_model.api_security` logger (path, method, status, duration,
  caller, key label).
- Wiring is in `fiscal_model/api_security.py`; tests in
  `tests/test_api_security.py`.

### Validation transparency

- New `docs/VALIDATION_NOTES.md` provides root-cause analysis for the three
  biggest validation outliers (SS donut hole 12.2%, Biden CTC 8.9%, Biden
  estate reform 10.1%). Each case documents the mechanical, data, and
  methodological causes with quantified fix paths.

### Test coverage

- New `tests/test_input_validation.py` (38 cases) covering invalid and
  malformed inputs distinct from the existing edge-case suite: structural
  invariants, parameter bounds, non-finite inputs, extreme-but-valid
  numerical robustness, and phase-in/sunset exact-boundary behavior.

### Dollar-escape + scoring unit fixes (April 2026)

- Converted remaining non-raw `"""..."""` tables in `methodology.py` to
  raw strings so bare `\$` no longer triggers `SyntaxWarning` under
  Python 3.12+.
- Removed the `/1e9` and sign-flip heuristic in the bill tracker's
  auto-scorer. `final_deficit_effect` is already in billions with the
  positive=deficit-increase convention used by `cbo_manual_scores.json`,
  so the heuristic was producing inconsistent signs and magnitudes.
- Added `_escape_dollars` helper in `classroom_app.py` to prevent
  Streamlit from rendering dollar amounts as LaTeX in assignment and
  exercise text.

## April 2026 — UI reorganization

### Progressive tab disclosure

The UI now separates primary analysis from advanced features. Previously a
single `st.tabs()` row of five tabs (one of which was a container with a
radio sub-selector) carried everything.

**Primary tabs** (always visible):

- 📊 Results Summary
- 👥 Distribution
- 🌍 Dynamic Scoring
- 📋 Detailed Results

**Advanced** (collapsible `st.expander("🔬 Advanced Analysis")`):

- 📈 Long-Run Growth
- ⚖️ Policy Comparison
- 📦 Package Builder
- 📖 Methodology

All eight tabs are mapped to a unified dictionary for
`render_result_tabs()`; there was no API change for callers.

### Export enhancements

The bottom of Results Summary now offers three export paths:

| Option          | Format           | Use case                                |
|-----------------|------------------|-----------------------------------------|
| CSV download    | Spreadsheet      | Excel, further processing               |
| Text download   | Plain text file  | Email, sharing as attachment            |
| Copy-paste block| Code block       | Direct paste into Word, Google Docs     |

The text summary includes the policy name, deficit impact, year-by-year
breakdown, assumptions, and data sources.

### Uncertainty bands + CBO comparison

Sensitivity bands (default: ETI ± 0.1) are rendered alongside the central
estimate on the Results Summary tab, with an in-line comparison against
the nearest published CBO/JCT score from the validation database.
`fiscal_model/ui/tabs/results_summary.py` is the entry point for this
rendering. The validation comparator is in
`fiscal_model/validation/cbo_scores.py`.

### Backwards compatibility

100% backwards compatible — no public-API change. Tests in
`tests/test_ui_controller_smoke.py` exercise both the old and new tab
paths.

## Earlier milestones

- **State-level modeling**: top 10 states with SALT cap interaction,
  combined federal + state effective rates.
- **OLG model**: 30-period Auerbach-Kotlikoff-style generational
  accounting for Social Security and Medicare reform
  (`fiscal_model/models/olg/`).
- **Classroom mode**: 7 interactive assignments, Laffer curve explorer,
  PDF export; launched with `streamlit run classroom_app.py`.
- **Real-time bill tracker**: pulls from congress.gov, extracts
  provisions via LLM, stores in SQLite (`bill_tracker/`).
- **Tariff scoring**: 5 presets (universal 10%, China 60%, autos 25%,
  reciprocal), consumer price impact by income quintile.
- **25+ validated policies** against CBO/JCT/Treasury scores; see
  `docs/VALIDATION.md` for the full matrix and
  `docs/VALIDATION_NOTES.md` for diagnostics on outliers.
