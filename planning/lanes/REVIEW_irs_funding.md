# Lane REVIEW-irs-funding: score IRS money with CBO's published method

*Pre-registered 2026-12-24 against `claude/source-labels` @ `30fef265` (PR #410), in this
lane's first commit, before any module, scenario, target or page was edited. The outturn
is appended at the end, in the last commit.*

## 1. What is wrong today

Three pages score extra money for the IRS (FY2026–2035, $B, minus lowers the deficit):

| page | score | compared with |
|---|--:|---|
| `irs-enforcement-ira`, the 2022 law's $80B (archived) | −188.9 | CBO, −180.4 |
| `irs-enforcement-double`, $16B a year | −236.1 | no published figure; the row still carries −340 |
| `irs-enforcement-high-income`, $5B a year | −60.3 | nothing |

* **The comparison is not like for like.** The −188.9 is after the $80B cost. CBO's
  −180.4 is the revenue alone. CBO's own table from September 2022 prints the money too,
  $79.6B, so its figure after the cost is −100.8. The 4.7% gap on the page should have
  read 87%. `double_enforcement` has the same fault: the FY2025 budget prints −341.0
  before the cost and −236.7 after it.
* **The return on a dollar has no source.** The module uses 5.0, 4.0 or 7.0 dollars of
  revenue for the first billion, cuts that by 15% or 20% for each further billion, adds 15%
  for deterrence and takes off 5% for avoidance. None of the six numbers has a document.
* **The texts describe a start-up period the score does not have.** The code stores
  `ramp_up_years` and never reads it.
* **A wrong citation.** The high-income page credits two results ($20B raises $61B, $40B
  raises $103B) to CBO publication 59972 and FY2024–2034. They are in CBO's July 2020
  report, publication 56422, for 2021–2030.
* **The law has moved.** Congress took back $53.5B of the 2022 money, and the money left
  for enforcement had run out by March 2026. A bill to restore it, S. 4298, has been in the
  Senate since April 2026.

## 2. The method

CBO described its method in February 2024 ([publication
59972](https://www.cbo.gov/system/files/2024-02/59972-IRS-Rescissions.pdf), Box 1). The new
module does what the box says.

**Stated by CBO, used as stated**

1. A dollar for enforcement brings in $6.40 in total, over several years.
2. Money for operations support counts with money for enforcement.
3. The return falls 10% for every 10% that this spending rises above a base of about
   $10B, which is 10% above the 2024 appropriations.
4. It falls 3% a year after 2026, as taxpayers adapt.
5. It rises 5% for every 8% that spending on taxpayer services and modernization rises
   above a base of about $3B, 8% above the 2024 appropriations.
6. New staff bring in 25% of the full return in their first year, 75% in the second and all
   of it from the third.
7. Once the money has run out, about half of what earlier work would still have brought in
   is collected.
8. The rule gives the return on the last dollar, so each layer of money has its own return.
   The revenue from a sum of money adds the layers up.

**Timing.** CBO prints the yearly revenue lost if $5B were taken back in 2031: $3,415M,
$874M, $510M and $384M in 2031–2034, with nearly 20% later. Undoing rule 7 gives the share
collected in the year of the work and in each later year: 35.8%, 18.3%, 10.7%, 8.0%, and
27.2% after that, which I spread with a constant rate of decay.

**Where the report is silent.** Three points have two readings each, so there are eight
combinations:

* whether the two bases stay fixed in dollars or rise with the ordinary appropriations;
* whether "10% for every 10%" compounds on the last level reached, or goes by steps of a
  tenth of the base;
* whether each year's increase goes through rule 6 when money is taken back, or a cut falls
  on trained staff.

The report's own Table 2 settles them. It prints three cases, $5B, $20B and $35B taken back
from the last years first, which lose $5.2B, $43.6B and $89.2B of revenue. I take the
combination with the smallest mean absolute gap on those three totals. Nothing else is
chosen, and no constant is fitted.

## 3. The test

Six other CBO estimates print the money and the revenue year by year. None of them is used
in §2.

| CBO estimate | money, $B | revenue, $B |
|---|--:|--:|
| [July 2020](https://www.cbo.gov/system/files/2020-07/56422-CBO-IRS-enforcement.pdf), option 1 | +20.0 | +60.6 |
| July 2020, option 2 | +40.0 | +103.1 |
| [September 2022](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf), the 2022 law | +79.6 | +180.4 |
| [January 2023](https://www.cbo.gov/publication/58894), H.R. 23 | −71.5 | −185.8 |
| [October 2023](https://www.cbo.gov/system/files/2023-10/Whitehouse_letter-SA1226_10-16-2023_1.pdf), S.A. 1226 | −25.0 | −48.8 |
| [November 2023](https://www.cbo.gov/publication/59719), H.R. 6126 | −14.3 | −26.8 |

They came before the February 2024 report and used earlier versions of the method, so an
exact match is not expected. The ordinary appropriations are Table 1 of the February 2024
report, with 2024's amount used for 2021–2023. Nine tenths of the 2022 law's money is for
enforcement and operations support.

**The rule.** The module is adopted if the mean absolute gap on the six revenue totals is
25% or less and none is above 50%. If not, the pages use CBO's September 2022 estimate per
dollar of money, $2.27, in the same years after spending, and say so.

Three more CBO estimates (March 2024, March 2025, January 2026) print only totals and not
the years in which the money would have been spent. They are recorded and not tested.

## 4. The rows

| row | what is scored | compared with |
|---|---|---|
| `ira_enforcement` | the 2022 law's money, on CBO's years FY2022–2031 | **−100.8**, CBO, September 2022: 180,388 − 79,600 ($M) |
| `double_enforcement` | the FY2025 budget's plan, $104.3B, on FY2025–2034 | **−236.7**, the FY2025 budget, Table S-6 |
| `irs_money_restored` (new) | S. 4298, $83.7B | **−100**, in a published range of −200 to −100, Committee for a Responsible Federal Budget, May 2026 |

* The FY2025 budget prints both the net effect and the receipts of its plan by year, so the
  yearly money is their difference: 2.7, 2.8, 2.2, 3.7, 14.7, 18.8, 19.5, 19.8 and 20.1 for
  FY2026–2034. It brings in nothing before FY2029, so I count the money before FY2030 as
  services and modernization, and nine tenths of it afterward as enforcement and support.
  It takes over from the 2022 law's money, so its staff are already trained.
* **Why the committee's figure and not the Yale Budget Lab's.** The committee says the bill
  would likely lower deficits by $100B or more, and that $100B to $200B follows from CBO's
  past estimates. [Yale](https://budgetlab.yale.edu/sites/default/files/2026-04/TBL-Warren-20260415.pdf)
  says $998B. Yale multiplies audit revenue by 2.5 for people who pay more because others
  are audited. CBO leaves that out of its estimates, as it does the wider economic effects,
  so Yale's is a different kind of figure. The page names it and says why it is higher.
* The targets move through the ledger, in one commit, and are first scored in the next.
* These rows were never fitted and stay in the Real-policy group.

## 5. The pages

* **`irs-enforcement-double` becomes "Restore IRS Funding"**, with S. 4298's amounts:
  $45.6B for enforcement, $25.4B for technology and operations support, $9.6B for taxpayer
  services and $3.1B for modernization. The bill starts in fiscal 2026, which is over, so
  each year's amount is spent one year later, in FY2027–2032. The id stays.
* **`irs-enforcement-high-income`** keeps $5B a year, from FY2027. CBO's return already
  assumes that the IRS looks mainly at high-income people and corporations, so the page no
  longer adds a higher return of its own.
* **`irs-enforcement-ira`** stays archived and scores the 2022 law's money.
* All three show the money as spending and the collections as revenue. The dynamic view
  treats them the same way.
* Each page says what the method leaves out and gives the range the eight combinations span.
* The page stays in the illustrative group, where the owner put it.

## 6. What I expect, and what I had already seen

**Disclosure.** I read every figure above before writing this. I also worked some of it out
by hand: the 2022 law's revenue in 2030 at about $40B against CBO's $34.9B, S.A. 1226 at
about $54B against $48.8B, the $5B case at 10.8 to 11.9 against an implied 9.5, and $210B
to $230B of revenue from S. 4298. I noticed too that applying the return at 2031's level of
spending to the whole $5B gives 9.54. I do not use that reading, because it ignores rule 5
and has no counterpart for new money. So this is a check of the method by someone who has
seen the answers, and the outturn will say so.

**Predictions**

* Mean absolute gap on the six tests: 10% to 25%.
* `ira_enforcement`: −100 to −150, a gap of 0% to 50%, up from the 4.7% that compared two
  different things.
* `double_enforcement`: −30 to −115, 50% to 90% under the Treasury, whose return on a dollar
  has always been higher than CBO's.
* `irs_money_restored`: −105 to −155, inside the committee's range.
* The $5B page: −50 to −140.
* The Real-policy average rises by 0.5 to 2 points. The rest of the scorecard, all 44 option
  checks, leave-one-out and the other 58 proposals do not move.

## 7. Not done here

* The effect of audits on people who are not audited. Yale and the Treasury estimate it.
  CBO does not count it.
* Staff cuts. Yale puts the revenue lost to the IRS's lower staffing at $598B over
  2026–2035. That is a change in how the law is run, and CBO's baseline already has some
  of it.
* CBO's February 2026 baseline came before the January 2026 appropriations, which gave the
  IRS less for fiscal 2026 and took back another $11.7B. The pages stay on the calculator's
  baseline and say so.

## 8. Steps

1. This plan.
2. The data files with their sources, the module and its tests.
3. The two moved targets and the new row in the ledger, then the first scoring.
4. The pages, their names and texts, the closest-figure records, the outside estimates
   (waiting for the owner's check) and draft gap notes.
5. Erratum, changelog, docs, Ask, export, website, outturn.

## 9. Outturn

*Written 2026-12-24, in this lane's last commit.*

### 9.1 The method

**The choice.** Of the eight combinations, one comes closest to the three cases in the
report's Table 2, with an average gap of 4.7%: −11.2%, +0.3% and −2.8%. In it the bases rise
with the ordinary appropriations, the fall in the return compounds on the last level reached,
and a cut goes through rule 6. The other seven are 9.6% to 37.6% away.

**The six tests.** The average gap is 12.9% and none is above 27.4%, so the module is adopted.

| CBO estimate | CBO's revenue, $B | calculator | gap |
|---|--:|--:|--:|
| July 2020, option 1 | +60.6 | +71.9 | 18.6% over |
| July 2020, option 2 | +103.1 | +131.4 | 27.4% over |
| September 2022, the 2022 law | +180.4 | +187.1 | 3.7% over |
| January 2023, H.R. 23 | −185.8 | −196.5 | 5.7% over |
| October 2023, S.A. 1226 | −48.8 | −52.1 | 6.7% over |
| November 2023, H.R. 6126 | −26.8 | −30.9 | 15.5% over |

* Two other combinations do better on the six tests, 7.1% and 9.2%, and one a little better,
  11.9%. I kept the one that the rule in §2 picked.
* **A slip before the tests.** The first runs of the choice picked another combination, at about
  10.5%. Money taken back in full left a rounding crumb of 2e-15, and the calculator read that as
  the money still being there. I fixed it before I ran any of the six tests.

### 9.2 Against the predictions

| | predicted | result |
|---|---|---|
| average gap on the six tests | 10% to 25% | 12.9% |
| `ira_enforcement` | −100 to −150 | −107.5, 6.7% over CBO |
| `double_enforcement` | −30 to −115 | **−165.5, outside**, 30.1% under the budget |
| `irs_money_restored` | −105 to −155 | **−103.7, just outside**, inside the committee's range |
| the $5B page | −50 to −140 | −84.8 |
| the Real-policy average | 0.5 to 2 points higher | **1.5 points lower**, 29.7% to 28.2% |
| everything else | does not move | does not move |

* **Why the budget row missed.** My hand estimate left out two things. The plan carries on from
  the 2022 law's money, so the work already begun is collected in full, where without the plan
  half of the rest is lost. And the money for services before FY2030 raises the return on the
  2022 law's own enforcement money.
* **Why the average fell.** The two old IRS rows were 43.5% away on average and the three new
  ones are 13.5%. The other 50 rows stay at 29.1%. Without the new row the average would be 28.7%.

### 9.3 Where the plan is wrong

* **§1's table swaps two scores.** The live `irs-enforcement-double`, $16B a year, showed −60.3,
  and `irs-enforcement-high-income`, $5B a year, showed −236.1. The erratum and the changelog
  have them the right way round.
* **§4 and §7 say that CBO leaves out what people pay because others are audited.** That is true
  of its December 2018 option and its July 2020 report. The February 2024 method includes a modest
  amount of it in the $6.40 (Box 1, on voluntary compliance), and gives no size. I had written the
  wrong sentence in nine places and corrected all of them. No score moved. It is one reason why
  the calculator is well over the two cases from July 2020.
* **§4 says that Yale multiplies audit revenue by 2.5.** That is its March 2025 method. Its letter
  on this bill names deterrence as one of four mechanisms and gives no multiplier.
* **§7 dates the last appropriations to January 2026.** Public Law 119-75 was signed on February 3,
  and CBO's February projection counts laws passed by January 14.
* **§1 says the texts describe a start-up period.** `docs/METHODOLOGY.md` and the exported notes
  did. No proposal page said it.

### 9.4 What I built differently from the plan

* **A published range is shown as a range.** The committee gives no single figure for the bill. The
  plan carried −100 as the figure to compare with, and the page then read "about 4% off the
  published score of −$100.0B". A source record can now say that its document prints only a range,
  and every page shows both ends and says that the calculator's figure is inside. The Audit table
  keeps the 3.7%, because the row is in the average, and says which end it is measured from.
* **The tax policy that also spends.** The year-by-year working and the economic feedback had no
  place for outlays in a tax policy. They have one now.
* **Explore's list.** Since pull request 407 changed the wording in its gap column, the list had
  been up to 60 pixels wider than the window at widths between a phone and a desktop. The column
  is wider now, its text wraps on tablets, and the layout check looks at two more widths.

### 9.5 How much these scores can carry

* **Two of the three comparisons rest on CBO.** The module follows CBO's method, the 2022 row is
  set beside CBO's estimate, and the committee took its range from CBO's estimates of earlier
  bills. The small gaps show that the rules are applied much as CBO applies them. The Treasury,
  which uses its own method, expected 43% more.
* **The 3.7% is a distance to the edge of a rough range.** I registered that edge in advance,
  because it is the amount the committee calls likely. From the middle of the range it would be
  30.9%.
* **The Treasury's return is higher on the same money.** The FY2025 budget has taking back $20.2B
  lose $126.6B through 2034 (Analytical Perspectives, Table 18-2). CBO's February 2024 report has
  $20B lose $43.6B.
* **The last take-back.** All $11.7B came out of operations support. With it, the Senate bill would
  read −$103B to −$130B and the $5B page −$91B to −$101B, depending on which years lose the money.
  Both pages say so. The calculator has that take-back lose $50B to $75B of revenue. CBO's estimate
  of January 2026, one of the three I recorded and did not test, is $38.6B.
* **Yale's figure for the bill is almost ten times the calculator's.** Its letter says "raise",
  and gives a net return that fits a figure after the cost. The page names it.
* **Not used.** CBO's December 2018 volume has an option that spends $20B on enforcement and brings
  in $55.3B over 2019–2028.

### 9.6 What waits for the owner

* **The "Double IRS Enforcement" page now scores another proposal**, the Senate bill. Old links
  still open it. If the owner prefers the old design, it can come back on this method.
* **One draft note** on a gap over 15%, for the budget row. It is not on the site until approved:
  "The Treasury expected more tax from each dollar for the IRS than CBO does, and this calculator
  follows CBO. The same budget has taking back $20.2B of the 2022 law's money lose $126.6B of tax
  through 2034. CBO had $20B lose $43.6B."
* **Three records in the published-estimates ledger**, marked `pending_check`: CBO's figure for the
  2022 law, the committee's range and Yale's figure.

### 9.7 Checks

* The full Python suite ran on the commit with the export: 6,657 tests passed, 7 were skipped and
  3 failed. A stand-in for a score lacked the outlay path that every real score has, and two tests
  held the old list of proposals without a published score. All three pass now.
* All 545 website tests, the type checks, the build, `ruff` and the three accuracy limits that CI
  applies pass. The layout check is clean on 82 page views.
* I compared all 61 proposals with the version on `main`. Only the three IRS proposals moved.
* I read the three pages, Compare, Budget, the share card, Explore's list and the Audit table as a
  visitor sees them, on a desktop and a phone.
