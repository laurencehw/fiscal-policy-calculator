# A second reading of the whole site

Date: 1 January 2027. Status: done, outcome in section 6. Owner decision needed: none before the
merge, but see section 3 on one figure that moves.

## 1. Why

The review of 22 December led to 95 merged changes. Each one corrected the texts it knew about. Nobody had
read the site as a whole since. So the text of all 108 pages was taken from the built site and read again
in four parts: taxes and credits of people, taxes on companies and payrolls with tariffs and the archived
pages, the general pages, and the classroom with Ask's notes. A second model read every page and listed
contradictions, outdated sentences and figures that do not add up. Each finding is checked against the
code or a source before anything is changed, and the ones that turn out to be wrong are listed too.

A first check needed no reader: on all 76 proposal pages the yearly amounts add up to the ten-year total.

## 2. What the first two readings found

**No score is wrong.** The findings are about sentences beside the scores. The ones that held:

*One fact told in two ways*

- The page on ending the company minimum tax gives the Joint Committee's estimate as $222.2B in one place and
  $220.0B in another, and tells readers to quote the second. The Committee's table (JCX-18-22, p. 1) has
  $222,248 million. See section 3.
- What today's deduction for state and local taxes costs in fiscal 2026 to 2030 ($223B), and the same for mortgage
  interest, were worked out with a quarter of each tax year's tax arriving in the next fiscal year. No document
  was found for that quarter. The scores use 40%, from the Joint Committee's estimate of the 2017 law.
- The table of who pays under the Keep Your Pay Act says that the score adds up families one by one. That holds
  for the two credits alone. The deduction and the rates are worked out on tax returns.
- Three credits are scored family by family, and their pages show a second estimate that adds up the
  same families. It is not a second method. It also leaves out the $500 credit that a family loses when a
  17-year-old joins the child credit, so it comes out $2B to $2.5B a year apart from the page's own table.
- A surtax page quotes one run of the calculator as $1,692B and as $1.63 trillion. The first is for
  calendar years and the second for fiscal years, and neither text says so.

*Outdated or incomplete*

- The most a worker without children can get in 2027 under today's law is $685 (IRS, Rev. Proc. 2026-35). The page has
  CBO's projection of it, $681.
- The example of a rate change in the methods still has the incomes of an earlier version.
- The page on covering state and local workers under Social Security says nothing about work, though the
  household calculation can't answer the question for it.
- Small ones: which years a figure is for, which of two gaps a sentence names, what a typed amount rests
  on, and the count of other surtaxes on the site.

*Needs more than a sentence*

- The 28% limit on gifts to charity rests on a typed amount that was set to reach a figure without a
  document. Its page says that the score is worked out like the others and shows an error range from
  tested checks. Here the sentences are corrected. The score gets its own plan.

## 3. One published figure moves

`repeal_corporate_amt` is one of the tuned comparisons and one of the ids in `validation/holdout.py`, which are
meant to keep their targets. Its figure, $220.0B, was the Committee's $222.2B rounded. It moves through
`target_revisions.py`: registered in this commit, first scored in the next. No amount in the model changes.
The row shows nothing about accuracy, before or after.

The guard in `validation/loo.py` leaves a row out when its amount is its target divided by ten. It now looks at every
figure that the row has had, because the amount behind this row was set from the rounded one.

## 4. What I expect

- No score, no table of who pays and no total with economic feedback moves.
- Option checks and real-policy checks stay as they are: 8.7% over 54 and 26.3% over 75.
- The company minimum tax row: 3.0% becomes 1.9% to 2.1%. The tuned average: 10.7% becomes 10.6%, over 11.
- The cost of today's deductions, as the pages quote it: state and local taxes $223B becomes about $228B
  (2026 to 2030) and stays $94B (2031 to 2035); mortgage interest in fiscal 2030 is 5% and no longer
  10% under the Joint Committee's list. Nothing else rests on these sums.

## 5. Readings three and four (added 1 January 2027, 20:50 UTC, before the changes)

The general pages gave 11 findings and the classroom with Ask's notes 15. They are checked one at a
time, and the outcome says which held. Two parts need more than a sentence.

**The States page.** Its tax rates are typed in and old. Georgia has 5.49% and a deduction of $5,400, where tax year
2025 has 5.19% and $12,000. North Carolina has 4.5% (4.25%), Michigan 4.05% (4.25%), Ohio 3.5% at the
top (3.125%), and New York has the brackets of 2022. The federal part uses the standard deduction from
before the 2025 law, $15,000 and not $15,750. The median incomes are about ten years old, and the average
deduction, the share of people who itemize and the combined rate of all state and local taxes have no source.

- The ten states' rates, brackets, deductions and exemptions become those of tax year 2025: Tax Foundation's
  tables for 2025 and 2026, the Ohio Revised Code (section 5747.02) and California's Franchise Tax Board.
- The federal part takes today's law of 2025 from `microsim/year_law.py`, as the household tables do.
- Median incomes come from the Census Bureau's brief ACSBR-028, for 2025.
- How many returns deduct state and local taxes, and how much they paid, come from the IRS file that already
  prices the cap by state. The combined rate is dropped.
- Most state rates move by less than a point of income. Georgia falls by 0.6 to 2.5 points, and North
  Carolina by 0.3 to 1.2. The cost of lifting the cap does not move, because it never used the typed columns.
- The older app's tab follows one average itemizer per state. It takes the calculation of the site instead.

**One more rounded figure.** The audit page compares a 28% corporate rate with -$1,347.0B, and the page with every
published estimate has the same line of the Treasury's table at -$1,349.9B. The table has $1,349,941 million (report
p. 239). `biden_corporate_28` moves through the ledger, registered in this commit and first scored in a later one.
Its gap becomes 29.2% (29.1%). The average of the real-policy checks stays at 26.3% over 75.

## 6. What came out (added 1 January 2027, 20:59 UTC)

**Most of the 54 findings held.** Two that did not: CBO's table of July 2022 on insulin is headed 2022-2032, as Ask's
note says, and the comparison for the clean vehicle credits covers the same two credits as the page. One sentence on
that page was wrong all the same. It said that a company's vehicles are left out, and only the larger credit for
heavy trucks is.

**No score, no table of who pays and no total with economic feedback moved.** The tuned row on the company minimum tax
is 2.0% off (3.0% before), and the tuned average 10.6% (10.7%), over 11. The row on a 28% corporate rate is 29.2% off
(29.1%). The option checks stay at 8.7% over 54 and the real-policy checks at 26.3% over 75.

**The sums on today's deductions.** The deduction for state and local taxes costs $227.6B over fiscal 2026 to 2030 in
the calculator, 19% under the Joint Committee's list (21% before). The one for mortgage interest costs $196.7B, 22% under.

**The States page.** The cost of lifting the cap did not move. Three expectations missed.

- New York's rate falls by up to 2.3 points, from 8.9% to 6.6% of income at $1 million. The plan named the old brackets
  and not what follows from them. It is the largest change at high incomes on the page.
- North Carolina falls by up to 0.5 points, and the plan had 0.3 to 1.2. Georgia falls by 0.3 to 2.5, and the plan had
  0.6 to 2.5.
- Ohio's rate rises by up to 1.1 points, at $30,000. The old table left out that its tax starts with a fixed amount.

**The classroom.** Checking the findings turned up more than they named.

- Two exercises printed a formula and then marked its result wrong: a tax rise above $400,000, where the formula gives
  $456B and the check wanted $488B within 2%, and a 10% tariff ($2,173B against $2,426B within 5%). The prompts now say
  that the calculator does more than the formula, and the checks are as wide as that difference (10% and 15%).
- The exercise on generations said that the net lifetime tax rate rises for younger cohorts, and in its model it falls,
  from 17.7% to 16.7%. It named two causes that the model does not have. Another question asked for cohorts that are not in
  the model, and the benefit cut of 20% was entered as one of 20 points, which is half of the benefit.
- The model let a tax that begins in 2025 reach back to the years before. The cohort that retires in 2025 paid three
  points more for it. Now it pays nothing, which is what the exercise says.
- The fiscal gap was defined with the wrong sign on today's debt, and the effect of the discount rate was given as a
  factor of ten where it is four.
- Three sliders could not reach their own starting value or gave a hundred times the amount at half a percent.

**Not done here.** The 28% limit on gifts to charity still rests on a typed amount. It is on the roadmap.
