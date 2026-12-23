# Lane REVIEW-todays-law: score the household proposals against today's law

*Pre-registered 2026-12-23 against `claude/distribution-sources` @ `1ea9050f`
(PR #403), in this lane's first commit, before any module, scenario, target or
page was edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

Every proposal page says its score is a change from CBO's February 2026
baseline. That baseline contains the July 2025 tax law (P.L. 119-21). Four live
proposals are scored from older law anyway, because their module repeats one
typed-in annual amount that was set before July 2025:

| proposal | the score today | what the figure really starts from |
|---|--:|---|
| Restore the 2021 child credit (`ctc-expansion-2021`) | +$1,600.0B, 160 every year | a CBO and JCT estimate from 2021, when the credit was due to fall to $1,000 in 2026. Today it is $2,200 and rises with prices |
| Estate exemption of $3.5M and a 45% rate (`estate-exemption-3-5m`) | −$450.0B, 45 every year | a rounded 2021 score of a broader bill, when the exemption was due to halve in 2026. Today it is $15M |
| End the estate tax (`estate-repeal`) | +$350.0B, 35 every year | this repository's own guess |
| Repeal the individual AMT (`amt-repeal-individual`) | +$450.9B | the AMT that would have returned in 2026. CBO now projects $7B to $8B a year |

Three more have the wrong status or the wrong comparison:

* **Eliminate the SALT deduction** (`salt-deduction-eliminate`) is never scored.
  Its list price, −$1,621.0B, is CBO's estimate from December 2024 on a law where
  the $10,000 cap lapsed after 2025.
* **IRS enforcement funding** (`irs-enforcement-ira`, −$180.4B) is marked as law
  in force. Congress has since taken back $41.8B of the enforcement money the
  2022 law gave the IRS, and the account held $85 million on 31 March 2026
  ([TIGTA, September 2026](https://www.tigta.gov/sites/default/files/reports/2026-09/2026ieR014fr.pdf)).
* **Extend the 2022 clean-energy credits beyond 2032**
  (`ira-clean-energy-extend`) assumes credits that still run to 2032. The July
  2025 law ended or cut most of them.

**Disclosure.** Nothing here is a blind test. Before writing this I read every
published figure below, ran trial calculations of all four scores, tried two
versions of the household file and three of the estate tax, and saw how each one
compared with its published figure. §2 says why each version was chosen. §4.4
lists the versions I did not choose and what they gave.

## 2. The mechanisms, fixed here

Each module gets a third mode beside `reported` and `derived`. The defaults do
not change, so tracked bills, Tailor, the older scorecard rows and leave-one-out
keep today's behavior. The new modes answer year by year through
`Policy.scores_by_year()`.

### 2.1 Child credit

*What is compared.* Today's credit, from CBO's February 2026 tax parameters: the
amount per child ($2,200 in 2026, $2,300 in 2027, $2,700 in 2035), the refundable
part, the 15% phase-in above $2,500 and the $200,000/$400,000 phase-outs. Against
it, the 2021 credit: $3,000 a child, $3,600 under six, fully refundable, 17-year-olds
included, the extra amount phasing out from $112,500 and $150,000. The 2021
amounts are not indexed, as in the 2021 law. Where today's credit is larger, the
family keeps today's.

*Who is counted.* Families in the Census Bureau's survey (CPS ASEC 2024) at the
Census Bureau's own weights. The rest of the site uses a copy of that file
adjusted to match IRS totals. I do not use it here, because a refundable credit
reaches families who file no return and the adjustment removes most of them:

| children under 17 in families earning too little for the full credit | share |
|---|--:|
| [Columbia, for 2025](https://povertycenter.columbia.edu/sites/povertycenter.columbia.edu/files/content/Publications/Children-Left-Behind-OBBBA-Child-Tax-Credit-CPSP-2025.pdf) | 28% (19.3M) |
| [CBPP, from Tax Policy Center table T25-0258, for 2026](https://www.cbpp.org/research/federal-tax/to-strengthen-economic-security-policymakers-should-expand-the-child-tax) | 28% (19.3M) |
| the survey file | 28.0% in 2025, 27.4% in 2026 |
| the adjusted copy | 17.5% in 2025, 17.0% in 2026 |

The survey file also comes closer to CBO's cost of today's credit. CBO has $126.0B
for 2026, which includes about $10B to $11B for the $500 credit for other
dependents. The survey file gives $112.1B for children alone and the adjusted copy
$127.4B.

*Incomes* grow with CBO's wages per return. Unmarried parents use
head-of-household brackets and deduction. A 17-year-old who moves to the larger
credit loses the $500 one.

*No behavioral response.* The module's flat 5% has no source, and conventional
estimates hold work and total income fixed.

*Known gap, left alone.* The file counts only wages as earnings. Self-employment,
farm, rental and pension income is missing, about $195B among families with
children. Adding it back would lower the score from $700.6B to $643.7B. It would
also move the share of children below the full credit from 28.0% to 24.7%, away
from the published 28%. The file stays as it is and the page says so.

### 2.2 Estate tax

Let `R` be CBO's projected estate and gift receipts on the starting law, `X(E)`
the total amount by which estates exceed an exemption `E`, `E0` the starting
law's exemption, and `f` = 0.9267 the share of the top-rate tax the IRS actually
collects at the anchor year (already in the module). Receipts arrive one fiscal
year after the death. The taxable amount above any exemption is

* `R / (0.40 · f) · X(E) / X(E0)` when `E` is above `E0`, and
* `R / (0.40 · f) + X(E) − X(E0)` when `E` is below `E0`,

and a proposal's revenue is `f` times the rate times that amount, summed over
rate steps. So CBO's own projection carries everything above the starting law's
exemption, and the counts below carry only the part between the two exemptions.
With no exemption left to tax, as in a repeal, the loss is exactly `R`.

* **Receipts**: CBO's *Revenue Projections, by Category*, February 2026 edition,
  from the public `US-CBO/cbo-data` repository at the commit the other CBO tables
  here are pinned to. $35.2B in FY2027 to $47.2B in FY2035.
* **Counts**: [Tax Policy Center, 10 August 2026](https://taxpolicycenter.org/taxvox/who-would-be-affected-decrease-estate-tax-exemption):
  3,900 taxable estates at $15M, 12,300 at $5.17M, almost 100,000 at $1.19M.
  Straight lines in logs between the points, and the IRS's own mean excess above
  $15M. The article also says no more than 10,000 at $10M or at $7.5M, and the
  curve gives 6,039 and 8,235.
* **Exemption today**: $15M for 2026, $15.48M for 2027
  ([IRS](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2027-taxpayers-continue-to-benefit-from-the-working-families-tax-cuts)),
  then CBO's chained CPI. The proposal's $3.5M is a fixed figure, as in
  [S. 4196](https://www.vanhollen.senate.gov/imo/media/doc/strengthen_social_security_by_taxing_dynastic_wealth_act_119.pdf).
* **Response**: the module's default. A higher rate shrinks reported estates
  (elasticity 0.16, sourced), and 10% moves into lifetime gifts (no source; it
  was in the module before). Together they take 11.4% off. A repeal has none.
* **Growth** of the size distribution: the module's 3.82% a year.

`estate-repeal` uses the same path. Its description will say that it ends the
gift tax too, because CBO's receipts and the published figure both include it.

### 2.3 AMT repeal

CBO's own projection of individual AMT liability, year by year: $7.0B in 2026 to
$8.2B in 2035. No response.

### 2.4 What stays out

* Estate: portability, state death taxes, trusts, valuation rules, the $1M gift
  exemption in S. 4196.
* Child credit: indexing, monthly payments, take-up below 100%.
* AMT: business credits and other rules that depend on the AMT.
* Tracked bills and Tailor, which stay on the default modes.

### 2.5 What the pages show

* **The three with a wrong comparison.** SALT elimination quotes
  [Tax Foundation's −$207.2B](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction/)
  (Option 27, 2027–2036) and is still not scored. IRS funding and the clean-energy
  extension are marked as partly overtaken, with "not scored against today's law"
  as their answer, so a package on today's law leaves them out.
* **"Who pays" for the child credit** splits the total with the score's own
  results, family by family. Today's table uses the adjusted copy, which misses
  most of the families this credit reaches. The table will count families and leave
  out rates, because a third of the lowest fifth has almost no measured income.
* **Labels** carry the new comparison figures. The ids stay.

## 3. Targets and tiers

The rule for what counts as a test: a module that repeats a published *score of
the same policy* is not tested by another score of it (the 2017-law lane). CBO's
projection of what a tax collects is different. It is an input, as the tax base
is for every other row, and "repeal loses all of it" is the calculator's claim.
So the estate and AMT rows count as tests. The rule helps one and hurts the
other.

* **`ctc_2021_current_law`**, new: [Tax Foundation, 4 December 2026](https://taxfoundation.org/blog/child-tax-credit-expansion-cost/),
  Table 1, the 2021 credit restored permanently and not indexed, +$553.2B over
  2027–2036. That estimate leaves 17-year-olds out, so the row does too.
* **`amt_repeal_current_law`**, new: [Tax Foundation, Options 3.0, Option 38](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-individual-alternative-minimum-tax/),
  +$271.1B over 2027–2036.
* **`biden_estate_reform`**: nobody has published a ten-year score of a $3.5M
  exemption and a 45% rate on today's law. The nearest is
  [JCT's letter of 24 March 2021](https://www.sanders.senate.gov/wp-content/uploads/For-the-99.5-Act-JCT-Score.pdf),
  −$429.6B over FY2021–2031 for the "For the 99.5 Percent Act". The target moves
  from the rounded −$450B to the printed −$429.6B, and the row now scores that bill
  on its own law and years: rates of 45%, 50% above $10M, 55% above $50M and 65%
  above $1B, deaths from 2022, FY2022–2031, the exemptions that law had, and CBO's
  receipts from the January 2025 edition (June 2024 for the FY2023 actual). The
  bill also rewrote trust, gift and valuation rules, which the calculator does not
  score.
* **`eliminate_estate_tax`**: target unchanged at Tax Foundation's +$407.2B
  (Option 83, estate and gift tax). The row covers FY2027–2036, ten full years of
  lost receipts.
* **`biden_ctc_2021` and `repeal_individual_amt`** keep their old targets and
  their old mode, as rows with no page. The second is in the locked holdout.
* **Leave-one-out**: the two estate rows have no fitted constant left, so their
  held-out score is the scored one, as for the Social Security rows.

New outside figures also enter the published-estimates ledger as `pending_check`.

## 4. Predictions

*Computed by scratch scripts that change nothing. A difference of more than $1B is
reported as a miss.*

### 4.1 The proposals, FY2026–2035, $B (plus adds to the deficit)

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | total | before |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Child credit | 83.2 | 78.4 | 77.2 | 72.7 | 71.6 | 67.8 | 66.6 | 63.0 | 61.8 | 58.4 | **+700.6** | +1,600.0 |
| Estate, $3.5M and 45% | 0.0 | −37.9 | −40.2 | −42.4 | −44.8 | −47.4 | −50.1 | −53.0 | −56.2 | −59.5 | **−431.7** | −450.0 |
| End the estate tax | 0.0 | 35.2 | 35.9 | 35.6 | 36.2 | 37.4 | 39.2 | 41.4 | 44.0 | 47.2 | **+352.0** | +350.0 |
| Repeal the AMT | 7.0 | 7.0 | 6.9 | 6.8 | 6.8 | 7.2 | 7.5 | 7.7 | 8.0 | 8.2 | **+73.1** | +450.9 |

The child credit costs less each year because today's credit keeps rising with
prices and the 2021 amounts do not.

Two totals hardly move, and that says nothing about the old figures. The estate
cut's −$431.7B also lands beside JCT's −$429.6B by coincidence: JCT scored a
broader bill on a law with a lower exemption. The page says so and shows the
like-for-like comparison below.

### 4.2 The rows

| row | before | after | published | gap | tier |
|---|--:|--:|--:|--:|---|
| `ctc_2021_current_law` | | +580.8 | +553.2 | 5.0% over | real-policy check |
| `amt_repeal_current_law` | | +74.6 | +271.1 | 72.5% under | real-policy check |
| `biden_estate_reform` | −450.0 (0.0% off −450.0) | −331.0 | −429.6 | 22.9% under | Tuned → real-policy check |
| `eliminate_estate_tax` | +350.0 (14.0% under) | +402.7 | +407.2 | 1.1% under | real-policy check |

The 1.1% compares CBO's projection with Tax Foundation's and says little about the
calculator. If Tax Foundation's repeal starts with deaths in 2027 and books them a
year later, the like-for-like figure is 367.5, 9.7% under.

### 4.3 Tiers

| reading | before | predicted after |
|---|---|---|
| Tuned | 19 @ 3.5%, median 0.2%, 18 within 15 | **18 @ 3.7%**, median 0.5%, 17 within 15 |
| ... held in place | 28 @ 8.1%, 24 within 15 | 26 @ 8.2%, 22 within 15 |
| Real-policy checks | 40 @ 35.7%, median 28.7%, 12 within 15, 18 within 25 | **43 @ 35.3%**, median 28.4%, 13 within 15, 20 within 25 |
| ... retired held in | 42 @ 52.9% | 45 @ 51.4% or 51.3% (51.35 before rounding) |
| ... carried put back | 47 @ 34.8% | 50 @ 34.4% |
| Option checks (44 rows) and every class ceiling | 11.5% | **byte-identical** |
| Leave-one-out | 19 @ 32.2%, median 24.2%, 6 within 15 | **19 @ 32.5%**, median 24.2%, 6 within 15; Estate 12.2% → 14.4% |
| Published targets | 102 of 105 | 104 of 107 |
| Preset badges | 13 tuned, 34 real-policy, 1 option check | 10, 37, 1 |

### 4.4 What I tried and did not choose

| version | page | row |
|---|--:|--:|
| Child credit on the adjusted copy of the file | +510.2 | 386.8, 30.1% under |
| Child credit with the missing income added back | +643.7 | 524.8, 5.1% under |
| Estate from the counts alone, no CBO receipts | −440.2 | −337 to −343, 20% to 22% under |
| Estate bill at a flat 45% | | −263.0, 38.8% under |

The two estate versions differ by less than 3%. The one on CBO's receipts is
farther from JCT and was chosen because it keeps the score on the baseline the
page names.

Other checks I made on the way. On the counts alone, today's estate tax raises
$429.5B over FY2027–2035, between CBO's $352.0B and the budget office's $493.9B
([Analytical Perspectives, FY2027](https://www.whitehouse.gov/wp-content/uploads/2026/04/ap_8_receipts_fy2027.pdf)).
For the July 2025 law's exemption increase the counts give $137.1B over
FY2027–2034 against CBO's $191.4B and JCT's $211.7B, so they are probably low
between about $7M and $15M, and the estate score may be low with them.

On the survey file, Tax Foundation's four smaller options come out at 276.5 (its
205.5) for full refundability, 9.1 (14.8) for refundability from the first dollar,
7.5 (22.7) with no refundable limit, and 18.2 (42.7) for the last two together.

### 4.5 Packages and list prices

List prices: child credit 1,600 → 553.2, estate −450 → −429.6, AMT 450 → 271.1,
SALT elimination −1,621.0 → −207.2. The five starting packages keep the same
twelve picks. Deficit hawk goes from −7,430.4 to −7,410.0, generational steward
from −7,460.2 to −7,439.8 and egalitarian from −5,106.2 to −6,132.6. The other two
do not move. The estate cut stays in three packages at an older-law list price,
as `top-rate-39-6` does.

### 4.6 Child credit by income, 2026

Fifths of families, share of the total: 22.9%, 19.3%, 20.6%, 21.9%, 15.3%. On the
adjusted copy it would be 12.2%, 23.5%, 22.8%, 28.8%, 12.7%.

## 5. Falsification

The lane has failed its own test if any of these happen, and the outturn says so
rather than adjusting anything:

1. A proposal or a row is more than $1B from §4.
2. Any option check or class ceiling moves, or any proposal outside the four.
3. A tracked bill or a Tailor score moves.
4. The estate repeal differs from CBO's printed receipts in any year.
5. The four published "Who pays" tests move.

## 6. Left for later

* Self-employment, farm, rental and pension income in the household file.
* The same defect in the foreign-income and corporate proposals (the next two
  lanes).
* Why Tax Foundation's AMT figure is almost four times what CBO projects the tax
  to collect. I looked for a third projection on the law after July 2025 and found
  none.

## Outturn

*Written 2026-12-23, after the figures were exported. Nothing in the scoring was
changed after a result was seen, apart from the $500 credit in §7.2, whose rule is
the tax form's and which moved the score by $0.2B.*

### 7.1 Registered against measured

FY2026–2035, $B, plus adds to the deficit.

| | registered | measured | before |
|---|--:|--:|--:|
| Child credit | +700.6 | **+700.4** | +1,600.0 |
| Estate, $3.5M and 45% | −431.7 | **−431.7** | −450.0 |
| End the estate tax | +352.0 | **+352.0** | +350.0 |
| Repeal the AMT | +73.1 | **+73.1** | +450.9 |

No year of any of the four is more than $0.1B from §4.1.

| row | registered | measured | published | gap |
|---|--:|--:|--:|--:|
| `ctc_2021_current_law` | +580.8 | +580.8 | +553.2 | 5.0% over |
| `amt_repeal_current_law` | +74.6 | +74.6 | +271.1 | 72.5% under |
| `biden_estate_reform` | −331.0 | −331.0 | −429.6 | 22.9% under |
| `eliminate_estate_tax` | +402.7 | +402.7 | +407.2 | 1.1% under |

Every tier reading in §4.3 came out as registered (real-policy checks with the
retired rows held in: 51.3%), and so did the five starting packages in §4.5, to
the tenth of a billion.

Child credit by fifths of families in 2026: 22.6%, 19.3%, 20.8%, 21.9%, 15.4%,
against 22.9%, 19.3%, 20.6%, 21.9%, 15.3% registered. Many families have exactly the
same income at the cut points, so the fifths hold between 37.1 and 38.9 million
families. The table this replaces gave the lowest fifth of returns 5.6%.

Tax Foundation prints its own yearly path for the child credit: 68.1, 67.1, 61.6,
59.9, 55.6, 54.1, 50.2, 48.5, 44.9, 43.3 over 2027–2036. It falls in the same steps
as this one, because today's credit rises by $100 about every second year.

### 7.2 What differs from the plan

* **The child credit is $0.2B lower.** A 17-year-old who gets the larger credit
  gives up the $500 one. The tax form (Schedule 8812) phases the two credits out
  together and can refund part of the $500 one. My trial calculation did neither,
  and the module does both.
* **IRS funding and the clean-energy extension** carry the status "Scored against
  pre-2025 law", which §2.5 called "partly overtaken". That status is the one that
  prints "not scored against today's law" and keeps a proposal out of a package on
  today's law. Both pages moved to the archived group.
* **§1 has a wrong date.** It says the typed-in amounts were set before July 2025.
  The history shows they were typed in on 31 December 2025 (`d11bf2ca`), from older
  estimates or as a guess. The erratum says it correctly.

### 7.3 Falsification

| condition | result |
|---|---|
| 1. A proposal or row more than $1B from §4 | none |
| 2. An option check, a class ceiling or another proposal moves | none. The 44 rows are identical to the base commit, all 57 other proposals score the same, conventional and dynamic, and both gates pass |
| 3. A tracked bill or a Tailor score moves | none. I sent 74 Tailor requests and 14 bill provisions, four of them estate and two credit, through this tree and the base commit, and every answer is the same |
| 4. The estate repeal differs from CBO's receipts in a year | no difference in any year |
| 5. The four published "Who pays" tests move | none: 6.9, 0.9, 1.7 and 3.3 points |

### 7.4 What else had to change

* `estimate_estate_revenue`, `estimate_amt_revenue` and `estimate_ptc_cost` added a
  behavioral offset that has the sign of the revenue change, so their printed
  summaries made a proposal's effect larger where the score makes it smaller. No page
  uses them.
* Tax Foundation's ten years are calendar years, which it says on
  [its page about the guide](https://taxfoundation.org/tax-reform-guide/how-to-use/).
  The new source records and two older ones for the Social Security cap now say so.
* Archiving the IRS page left its topic with no row in Build, and Explore takes its
  topics from Build's list. The High-Income Enforcement page would have dropped out
  of Explore without a word. A website test caught it.
* The "Who pays" bars did not start at zero when every group's change was negative.
  On the child credit page that made a $334 gain look like nothing beside $506. Both
  bar charts on a proposal page now start at zero.
* The two new rows stay out of leave-one-out, because nothing in them is fitted.

### 7.5 What these scores do not settle

* **The AMT.** Tax Foundation's figure is 3.6 times what CBO expects the tax to
  collect, and its page does not say why. The row stays at 72.5%, and the page says that
  the source gives no reason.
* **The estate cut** may be low, because the counts put less wealth between $7M and
  $15M than CBO and JCT do (§4.4). Tax Foundation's Option 85, a $675,000 exemption and
  a 55% rate, would have been one more check. The counts start at $1.19M, and the module
  refuses to go below them, so I did not score it.
* **The estate repeal's 1.1%** compares two projections. It should never be quoted as
  this calculator's accuracy.
* **The child credit's 5.0%** hides larger misses on the smaller options in the same
  table (§4.4), and it would be 5.1% under with the missing income added back.
* The estate cut's list price in Build is still JCT's from 2021, because nobody has
  published a newer one. A few other list prices are on older law too. They are on the
  list for the wording lane.

### 7.6 Two gap notes waiting for the owner

`amt_repeal_current_law` and `biden_estate_reform` miss by more than 15%, so each
needs a note. Both are drafts in `miss_explanations.yaml` and stay off the site until
the owner approves them. The pull request quotes them in full.
