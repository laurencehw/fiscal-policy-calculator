# Lane REVIEW-source-labels: "published" only where somebody published it

*Pre-registered 2026-12-24 against `main` @ `6b012d04`, on top of the open starting-packages
branch (`4029be5f`), in this lane's first commit, before any module, page, label or test was
edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

The site compares each proposal with a published score. For eleven of the 114 comparison
rows, no document prints the figure it compares with. Nine of the eleven are still counted
as published, and six proposal pages show one with somebody's name on it:

| page | figure called published | credited to | what a document prints |
|---|--:|---|---|
| `aca-ptc-repeal` | −1,100 | CBO | nothing. CBO's June 2024 forecast of what the credits cost is close to it |
| `charitable-deduction-cap` | −200 | "Obama/Biden proposal" | nothing for charity alone. The budgets limited every itemized deduction and several exclusions |
| `tariff-steel-aluminum-25pct` | −60 | Tax Foundation | nothing, for any decade |
| `irs-enforcement-double` | −340 | "Treasury/Sarin-Summers" | −320, for half the money and before the 2022 law |
| `ctc-extension` (archived) | 600 | CBO | 735.3, with a second credit in it |
| `pillar-two-adoption` (archived) | −80 | JCT | −102.6 or +56.5, depending on what other countries do |

`/explore/aca-ptc-repeal` opens with "about 24% off the published score of -$1,100.0B",
tags the figure "CBO · published", offers "CBO's published score is -$1,100.0B" as a
sentence to quote, and says further down that the figure has no publication behind it.
Build repeats four of the six as list prices with the same names on them.

The two drug pages were corrected when their figures were withdrawn, but only in part. They
open with "No published score checks it", then give "93.3% from the published score" as the
check.

The other three rows (`repeal_individual_amt`, `cap_employer_health`, `eliminate_step_up`)
have no page and appear on `/audit` only.

The cause is one rule. A figure counts as published unless the calculator produced it. The
repository already has a stricter one, `figure_is_published`, which asks whether the source
on file prints the figure. So far only the starting packages use it.

**Disclosure.** I applied the stricter rule to all 114 rows with a script that writes
nothing before fixing it here, so the counts and averages in §3 are already known. The
outside figures in §2.3 were read before this was written.

## 2. The changes, fixed here

### 2.1 One rule

A comparison figure is published when a document outside this repository prints it for the
policy in the row. In terms of the records on file: a withdrawn figure never is; a
`line_item` is; a `line_item_differs` row is when its source, or either end of the range
several sources give, prints the figure within 1.5%; `secondhand` and `model_estimate` rows
are not. The reciprocal-tariff record gains the two estimates printed beside the one it
stores, because the comparison uses one of them.

The scorecard, the counts, the proposal pages, Explore's list, Compare, Build, the API and
Ask all read this one rule.

### 2.2 A page without a published score says so

The eight pages lose the gap, the "published" tag, "Why the estimates differ" and the
sentence that quotes the figure. They use the wording the site already has for a proposal
with no comparison, and add two things:

* one sentence saying why there is no published score, and
* the closest published figures, each with its amount, its years, what makes it different,
  and a link.

The rows stay on `/audit` with their gaps, marked "Not a published score".

### 2.3 What the pages will say

$B over ten years. Minus lowers the deficit.

| row | why there is none | closest published figures |
|---|---|---|
| `repeal_ptc` | Nobody has published a score of ending the credits. | [CBO and JCT, February 2026](https://www.cbo.gov/system/files/2026-02/51298-2026-02-healthinsurance.pdf): the credits are projected to cost 959 over FY2026–2035. A score would also count people who move to other subsidized coverage. |
| `cap_charitable` | Nobody has published an official score of a 28% limit on the charitable deduction alone. | [CRFB, December 2013](https://www.crfb.org/blogs/tax-break-down-charitable-deduction): 75 over 2014–2023, which it calls rough. [Tax Foundation, July 2026](https://taxfoundation.org/wp-content/uploads/2026/07/Options3_book_7-22.pdf): 169.0 over 2027–2036 for all itemized deductions, against today's limit. [CBO, December 2016](https://www.cbo.gov/budget-options/2016/52254): 171.5 over FY2017–2026 for all itemized deductions. |
| `steel_tariff_25` | The 25% rate on every country applied for less than three months in 2025, and nobody published a ten-year score of it. | [Tax Foundation, November 2026](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/): 311.0 over 2026–2035 for today's metal tariffs, which are mostly 50% and include copper. |
| `double_enforcement` | Nobody has published a score of this much extra enforcement money on top of the 2022 law. | [Treasury, May 2021](https://home.treasury.gov/system/files/136/The-American-Families-Plan-Tax-Compliance-Agenda.pdf): about 320 of revenue from an extra 80, before the 2022 law. [CBO, August 2022](https://www.cbo.gov/publication/58390): 180.4 of revenue over FY2022–2031 from the 79 in the 2022 law. Both are before the cost of the money. |
| `ctc_extension` | Nobody has published a score of extending the $2,000 child credit alone. | [CRS, November 2024](https://www.congress.gov/crs_external_products/R/HTML/R48286.web.html): 735.3 over FY2025–2034 with the $500 credit for other dependents. |
| `pillar_two_adoption` | JCT's estimates run from raising 102.6 to losing 56.5, depending on what other countries do, so there is no single score. | [JCT, June 2023](https://www.jct.gov/getattachment/07a143e4-277b-4344-b230-c499a9c16be3/OECD-Pillar-Two-Report-June-2023.pdf): those two, over FY2023–2033. |
| `expand_drug_negotiation` | Nobody has published a score of expanding Medicare's negotiation to 50 drugs. | [FY2025 budget, March 2024](https://govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf): 200 over FY2025–2034 together with rebates and cost caps for private insurance. [CBO, September 2022](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf): 98.5 over FY2022–2031 for the 2022 law's program. |
| `international_reference_pricing` | Nobody has published a score of capping every Medicare drug price at 120% of prices abroad. | [CBO, December 2019](https://www.cbo.gov/publication/55936): about 456 over 2020–2029 for a cap on selected drugs, before the 2022 law. |
| `repeal_individual_amt` | Nobody has published a score of repeal against the law before July 2025. | [Tax Foundation, July 2026](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-individual-alternative-minimum-tax/): +271.1 over 2027–2036, on today's law. |
| `cap_employer_health` | Nobody has scored a $50,000 limit. | [CBO, December 2026](https://www.cbo.gov/budget-options/62988): 825.7 over FY2027–2036 for limits of $12,000 and $29,100. |
| `eliminate_step_up` | Nobody has published a separate score of taxing gains at death with a $1 million exemption. | [CBO, December 2026](https://www.cbo.gov/budget-options/62994): 757.5 over FY2027–2036 with no exemption. |

They live in one table keyed by row, and a test requires an entry for every row whose
figure is not published and for no other. Every amount in it must also be in that row's
source record.

### 2.4 Names on the figures

The source text on these figures stops naming an organization that never printed them and
says that no published score exists. Eight labels in the API, in Ask and in the old app
carry one of the figures ("Repeal ACA Premium Credits (-$1.1T)"). They lose it, and the old
spellings keep working.

### 2.5 Build's list prices

A row without a published figure is listed at the calculator's own figure and says so. That
is already the rule for the two drug rows. The old app keeps its prices.

| row | today | after |
|---|--:|--:|
| `aca-ptc-repeal` | −1,100 | −840.8 |
| `charitable-deduction-cap` | −200 | −174.9 |
| `tariff-steel-aluminum-25pct` | −60 | −214.9 |
| `irs-enforcement-double` | −340 | −60.3 |

The two archived rows follow the rule as well (600 stays 600.0, and −80 becomes −61.2).
Build does not offer archived rows.

### 2.6 The audit page

Every row stays in its tier and in its average. Beside the averages for real proposals and
for tuned rows, the page prints the average over the rows with a published figure, and says
how many have none. The descriptions of the two tiers stop saying that every row is a
published score.

### 2.7 The enforcement page

Its score is what is left after the money is paid for, and no page says so. Both published
figures beside it are before that cost, so the page now states it. It also says how fast the
calculator's returns fall: past the seventh billion a year, an extra dollar brings in less
than a dollar. The score does not change.

### 2.8 Ask

The three tools that pass on a comparison figure say whether it is published. Where it is
not, they pass on the reason and the closest published figures in its place.

## 3. What I expect

* **No calculator score moves.** No constant, scored row, gap or tier changes.
* **Counts.** Published comparisons go from 112 to **103 of 114**, and among the 70 that are
  not option checks from 68 to **59**. The split by kind of source stays at 98, 8, 6, 2
  and 0.
* **Averages.** Real proposals stay at 33.6% over 51, and read **28.6% over 46** without the
  five that have no published figure. Tuned rows stay at 3.8% over 17, and read **4.6% over
  13** without their four. The first of those improves because the largest gap, 258% on
  steel, is one of the five. It says nothing about the calculator, so it is printed beside
  the full average and never in place of it.
* **Packages.** None changes. The starting packages have left these rows out since the last
  lane.

## 4. What I tried and did not choose

* **Keep the gap on the page under another name**, such as "reference figure". The reader
  would still see a percentage off a number that nobody published.
* **Move the comparisons onto the closest published figures.** Each of those scores a
  different policy, and a gap against one would measure the difference between two designs.
* **Withdraw the nine rows from the averages.** That would lower the average for real
  proposals by five points without testing anything. It is the owner's decision.

## 5. What this lane does not do

* It does not correct the comparison for the 2022 law's enforcement money, which I found
  while writing this. That row compares the calculator's figure, after the cost of the
  money, with CBO's revenue figure, before it. Several texts also describe returns that
  build up over years, when every year of the score is the same. Fixing the first moves a
  gap, so both get their own change next.
* It does not refresh the values tags. The new tags change two starting packages, so they
  get their own change.
* It does not add closest figures for the thirteen proposals that never had a comparison
  figure.

## 6. Amendment, 2026-12-24, before either comparison moved

*Written after the pages in §2 were built, with no pull request open, and committed before the
code it describes.*

### 6.1 Two of the eleven do have a published score

For most rows §2.3 says that nobody has published a score. That is a claim about everything
ever published, so I searched again for all eleven before letting the site make it. Two of
them do have a published score of the same policy. $B over ten years:

| row | compared with today | published score | calculator | gap today | gap after |
|---|--:|--:|--:|--:|--:|
| `steel_tariff_25` | −60 | **−123.9** | −214.9 | 258.1% | **73.4%** |
| `ctc_extension` | 600 | **692.8** | 600.0 | 0.0% | **13.4%** |

* **Steel and aluminum.** [Tax Foundation's tariff tracker of 3 March
  2025](https://www.wita.org/?p=52233), in the copy kept by the Washington International Trade
  Association, lists "Expanded Steel and Aluminum Tariffs" at $123.9B conventional and
  $123.5B dynamic, before other countries respond. It is the 25% tariff on every country,
  measured from the tariffs in force before it. The tracker itself now shows only today's
  50% version.
* **The child credit.** The [Tax Policy Center, May
  2025](https://taxpolicycenter.org/sites/default/files/2025-05/Options-to-Reform-the-Child-Tax-Credit-in-the-2025-Tax-Debate.pdf),
  Table 1 on page 5, puts "TCJA CTC changes only" at $692.8B over FY2025–2034. That is the
  $2,000 credit without the $500 credit for other dependents, which is the policy in this row.

I know of no score of the policy in the other nine rows.

### 6.2 What changes in the plan

1. **Both comparisons move onto the published score.** The rule is that a row is compared
   with a published score of its policy where there is one, whichever way its gap goes. One
   of these gaps falls and the other rises. Each new figure enters the target ledger in one
   commit and is first scored in the next.
2. **The child credit row leaves the tuned group.** Its yearly amount was set to give 600,
   and that amount does not change. Its gap to 692.8 is therefore a finding.
3. **Six pages, not eight, say that there is no published score.** The other two go back to
   showing a comparison.
4. **The sentences claim less.** They say "I found no published score of …" where §2.3 says
   that nobody has published one.
5. **Four rows get a closer figure than the one in §2.3**, printed first:

   | row | added |
   |---|---|
   | `repeal_ptc` | [CBO, July 2017](https://www.cbo.gov/system/files/115th-congress-2017-2018/costestimate/52939-hr1628amendment.pdf), Table 3: a bill that ended the credits in 2020 would have cut their cost by 530 over FY2017–2026. |
   | `double_enforcement` | [President's FY2025 budget, March 2024](https://www.govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf), Table S-6: about 104 of extra money would have brought in about 341, or 236.7 after its cost, over FY2025–2034. |
   | `expand_drug_negotiation` | [President's FY2024 budget, March 2023](https://www.govinfo.gov/content/pkg/BUDGET-2024-BUD/pdf/BUDGET-2024-BUD-26.pdf), Table S-6: expanding the negotiation would have saved 160 over FY2024–2033. It does not say how many drugs. |
   | `repeal_individual_amt` | [JCT, November 2017](https://www.finance.senate.gov/imo/media/doc/11.9.17%20JCT.pdf), page 2: repeal from 2018 would have cost 706.7 over FY2018–2027, on the law before the 2017 act. [Tax Foundation, June 2021](https://taxfoundation.org/eliminating-the-alternative-minimum-tax/): repeal from 2022 would have cost 395.1 over ten years, on the law before July 2025. |

6. **Build** lists the steel tariff at −123.9, not at −214.9, and the archived child credit
   extension at 692.8.

The 341 in the FY2025 budget is within 1.5% of the 340 that `double_enforcement` compares
with. It is not a score of that row's policy. It is for about two thirds of the money, and it
is before the money is paid for, while the calculator's figure is after.

### 6.3 What I expect now

I worked these out with a script that writes nothing before writing this section. No
calculator score moves.

| reading | on the branch today | after |
|---|--:|--:|
| Published comparisons | 103 of 114 | **105 of 114** |
| of those that are not option checks | 59 of 70 | **61 of 70** |
| Real proposals | 33.6% over 51 | **29.7% over 52** |
| with a published figure only | 28.6% over 46 | **29.2% over 48** |
| Tuned rows | 3.8% over 17 | **4.1% over 16** |
| with a published figure only | 4.6% over 13 | **4.6% over 13** |
| Real proposals, withdrawn rows put back | 47.3% over 53 | **43.3% over 54** |
| Held-out test, child credit row | 33.3% | **15.4%** |
| Held-out test, all 19 rows | 32.5% | **31.6%** |

**The average for real proposals falls by four points because a comparison figure changed.
The calculator did not get closer to anything.** The average over the rows with a published
figure rises, and it is printed beside the other one.

No starting package changes. The packages leave out every tariff and every archived row.

### 6.4 Two weak points in the new figures

* **The steel figure may be misprinted.** In the other five lines of the same list the dynamic
  figure is 86% of the conventional one. In this line it is 99.7%. If the $123.5B is right, the
  conventional figure would be about $143B and the gap 50%. I found no second copy to check it
  against.
* **The child credit row runs on other years than its figure.** The calculator's run covers
  FY2026–2035, ten full years at 60. The Tax Policy Center's covers FY2025–2034, with nothing in
  the first year and half as much in the second. On those years the calculator's amount would
  come to 540, which is 22% under. A later change will run every row on the years of its
  published figure.

## 7. Outturn

*Written 2026-12-24, in this lane's last commit.*

### 7.1 Against §3 and §6.3

* **No calculator score moved.** I compared the export with `main` for all 61 proposals: the
  ten-year score, the score with economic feedback and every yearly figure are the same.
* **Every reading in the table in §6.3 came out as written there**, from 105 of 114 to the
  held-out test at 31.6%.
* **Build.** The list prices moved as §2.5 and §6.2 say. The five starting packages hold the
  same policies in the same order.

### 7.2 What I built differently from the plan

* **Build's archived rows.** §2.5 says that Build does not offer them. It does not add them up,
  but it still lists them and still opens old links to them, so their prices had to be right
  as well.
* **The audit page** has a table by publisher. It gives rows without a published score a line
  of their own. Before, they were counted under the organization that their source text
  named.
* **"Where outside scorers disagree"** on the same page credited Yale's estimate of the
  reciprocal tariffs to CRFB, which had reprinted it, and showed JCT's two Pillar Two
  scenarios as two scorers who disagree. It now names who made each estimate and lists a
  policy only when two different scorers have a figure for it.
* **Home** counts only the proposals with a published score and gives both averages.
* **Three pages described their own score wrongly.** The child credit extension said that its
  score is built from families, and it repeats $60B a year. The page on drug negotiation said
  50 drugs, and the design is 50 a year. The page on double enforcement now gives what the
  money brings in and what it costs.
* **Two lines went that were not so.** On the five tariff pages, "Why the estimates differ"
  said that the check answers a different question, over a difference of 0.04%. On nine
  archived pages, a line gave the policy's price in a sum on Build that leaves archived
  policies out.
* **The tests.** One reads every reason and rejects a sentence that says nobody has scored a
  policy. Two of mine had said so and were wrong (§6.1).

### 7.3 Findings kept for later

* **Ten rows in the real-policy group were once tuned to an older figure for the same
  policy**, and their pages say that they were not tuned to match. $B over ten years:

  | row | compared with | calculator | gap | was set to |
  |---|--:|--:|--:|--:|
  | `extend_enhanced_ptc` | 350.0 | 365.7 | 4.5% | 350.0 |
  | `repeal_salt_cap` | 1,169.0 | 1,155.6 | 1.1% | 1,100.0 |
  | `ira_enforcement` | −180.4 | −188.9 | 4.7% | −200.0 |
  | `repeal_ira_credits` | −851.0 | −783.0 | 8.0% | −783.0 |
  | `carbon_tax_50` | −1,877.0 | −1,714.8 | 8.6% | −1,700.0 |
  | `biden_eitc_childless` | 162.6 | 178.0 | 9.5% | 178.0 |
  | `ctc_extension` | 692.8 | 600.0 | 13.4% | 600.0 |
  | `eliminate_salt` | −1,621.0 | −1,260.3 | 22.3% | −1,200.0 |
  | `eliminate_mortgage` | −367.9 | −256.8 | 30.2% | −300.0 |
  | `extend_tcja_amt` | 1,357.1 | 450.9 | 66.8% | 450.0 |

  The first is a plain mistake. Its constant was set to about $350B, which is the figure it is
  compared with now, so it belongs with the tuned rows. The others need a sentence on their
  pages. This is the next change.
* **`ira_enforcement` compares two different things.** The calculator's 188.9 is after the
  money is paid for, and CBO's 180.4 is before. That is also in the next change.
* **The withdrawn negotiation row could come back.** The ledger says it returns when somebody
  publishes a ten-year score of expanding the program after the 2022 law. The FY2024 budget
  prints one: −160 over FY2024–2033. The calculator gives −25.8 for those years, 84% less. I
  left the row withdrawn, because the budget does not say how many drugs it would add. Bringing
  it back would raise the average for real proposals, and that decision is the owner's, like
  withdrawing any of the other nine.

### 7.4 What waits for the owner

* **One draft note** on a gap over 15%, for the steel tariff. It is not on the site until
  approved: "This calculator taxes more imports: $219.4B a year, from CBO's list of steel and
  aluminum products as of 15 November 2025. Tax Foundation counted about $97B in March 2025,
  before the Commerce Department added 407 product categories in August."
* **Two records in the published-estimates ledger**, marked `pending_check`: Tax Foundation's
  123.9 and the Tax Policy Center's 692.8. The first comes from a copy of a page that has been
  rewritten and may be misprinted (§6.4), so it needs a second pair of eyes.

### 7.5 Checks

The full Python suite ran on the commit with the export: 6,606 tests passed, 7 were skipped and
one failed. That one counts the rows that ever left the tuned group. It names the child credit
row now and passes. All 532 website tests pass, and so do the type checks, the build, the layout
check over 74 page views, `ruff` and the two accuracy limits that CI applies.
