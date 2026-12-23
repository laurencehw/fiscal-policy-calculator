# Lane REVIEW-typed-in-pages: work out four scores that were typed in

*Pre-registered 2026-12-23 against `claude/corporate-receipts-2026` @ `c1eaf556`
(PR #406), in this lane's first commit, before any module, scenario, target or page
was edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

Four live pages show a score nobody worked out. Each repeats an annual amount that was
typed into the code so that ten years add up to a figure on file. The table gives
FY2026–2035, $B, and minus lowers the deficit.

| page | score | the typed amount | where it came from |
|---|--:|--:|---|
| Cap Employer Health Exclusion, at $50,000 | −449.5 | 31.2 a year | Set to reach −450. The nearest published score is CBO's from 2008, for a $17,280 cap. The calculator's own premium data gives **−54.1** for a $50,000 cap |
| Eliminate Step-Up Basis, with a $1 million exemption | −523.5 | 43.6 a year | Set near −500, which I cannot find in any document. The calculator's own method gives **−132.6** for that design |
| EITC Childless Expansion | +178.0 | 17.8 every year | A tenth of an older Treasury total, 178. The Treasury's 2024 list prints 162.6, on the law before July 2025 |
| Expand NIIT | −250.0 | 25.0 every year | JCT's November 2021 estimate, labeled "JCT 2024" |

So a page can say it taxes gains at death above $1 million while its number is four times
what the calculator gets for that tax.

Three more pages name the wrong comparison:

* **$50 carbon tax** (−1,714.8): the page says no published score of the design exists.
  Tax Foundation published one in 2019.
* **$25 carbon tax** (−1,066.8): it quotes CBO's December 2022 volume. CBO scored the
  option again in 2024 and in December 2026.
* **Repeal of the corporate minimum tax** (+219.5): it names JCT's 2022 estimate. Tax
  Foundation has one from July 2026.

**Disclosure.** Nothing here is a blind test. Before writing this I read every published
figure below and ran every calculation in §4 with scripts that change nothing. The
gains-at-death row repeats a blind reading that has been public on the audit page since 11
December. The method for the employer health limit was built after I had read CBO's
figure. No constant is set to a published score. §4.6 lists what I looked at and did not
choose.

## 2. The mechanisms, fixed here

### 2.1 A limit on the employer health exclusion

The page takes the design CBO scored in December 2026,
[Option 41](https://www.cbo.gov/budget-options/62988), third alternative. From January
2030 the part of an employer's health contributions above $12,000 for one person or
$29,100 for a family counts as income for the income tax. The payroll tax does not change.
Those limits are the median premiums of 2028, carried to 2030 with chained CPI, and they
rise with chained CPI afterward.

A new module, `fiscal_model/employer_health_limit.py`, works out

    revenue in a fiscal year = JCT's income tax cost of the exclusion
                               × (3/4 × share above the limit this year
                                  + 1/4 × share above it last year)

* **Cost.** [JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), Table 1, FY2026–30:
  255.1, 272.0, 287.0, 302.9, 327.3. After 2030 it grows with CBO's July 2026 path of the
  whole exclusion ([62539](https://www.cbo.gov/publication/62539), Table A-1): 603, 636,
  670, 705, 743, 784, 827 for FY2030–36.
* **Share.** Premiums of each kind follow a lognormal curve. CBO states the 50th and 75th
  percentiles ($15,200 and $37,500), and they fix it. Premiums start from the 2028
  medians and grow 5% a year, the rate in the same CBO report. Single and family plans
  have the weights the calculator already uses, 0.489 and 0.511.
* **No response is taken off.** Total pay is held fixed, so a cheaper plan becomes taxable
  wages. The 20% response the old page added has no source.

### 2.2 A tax on gains at death

The page takes the design CBO scored in December 2026,
[Option 47](https://www.cbo.gov/budget-options/62994), second alternative: what a person
leaves with a gain is taxed as if sold, with no exemption. The calculator already prices
that, from the wealth of people who die. This lane points the page at it, and the old
annual goes.

* The level of gains at death, $196.2B a year, stays. The owner decided that in November.
* The page also gives the score with a $1 million exemption, −132.6, because that is what
  it used to describe.
* A year's deaths are booked in the same fiscal year, from the first year on. CBO's tax
  starts in January 2027 and its first year is partial, $12.4B.
* `CapitalGainsPolicy` needs gains realized in life only when a rate changes. A design
  that changes no rate will no longer have to supply them. A test holds
  `cbo_opt51_gains_at_death` to the cent.

### 2.3 The childless EITC

The page takes the design
[Tax Foundation scored on 15 December 2026](https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/),
its second option: the 2021 credit, with the 2021 amounts raised for prices since then. In
2027 the largest credit is $1,883, reached at $12,310 of earnings, and it falls from
$14,560 for a single person and $22,020 for a couple, at 15.3% both ways. Today's largest
credit that year is $681.

* It is worked out family by family against today's credit, on the same raw Census file,
  the same income growth and the same calendar-to-fiscal rule as the child credit page
  (`fiscal_model/credits_current_law.py`).
* Ages 19 and over qualify, with no upper limit. The file does not say who is a student,
  so students aged 19 to 23 who live on their own count.
* "Who pays" comes from the same families as the score.
* Build measured this credit against three other proposals and found no overlap. The
  credit depends on earnings and adjusted gross income, which none of the three changes,
  so the answer stays zero and no longer needs a measurement.

### 2.4 The net investment income tax

The page repeats CBO's yearly estimate from December 2026,
[Option 56](https://www.cbo.gov/budget-options/63003), as the 2017-law pages repeat CBO's.
It starts in January 2027, so FY2026 is zero. The calculator has no data on active
business income by size of income, so it cannot check this one, and the row stays with the
tuned rows.

### 2.5 Two rules for what a page shows

* **Error bands.** A page shows a band from the pre-registered rows of its class, and only
  if they test at least three designs. For capital gains they test four, but three of
  those change the rate and one taxes gains at death. A page for a design that changes no
  rate now needs three such designs. Without the rule, the gains-at-death page would show
  a 14% band beside its own 48% gap.
* **Starting packages.** A list price enters a package's ten years, FY2026–2035. An
  estimate that covers fewer than five of them stays out. Only the $50 carbon tax fails
  this, because its estimate covers 2020–2029.

### 2.6 Names

The ids stay, so links keep working. The old names go to the alias table.

| id | new name |
|---|---|
| `cap-employer-health-exclusion` | Limit the Employer Health Exclusion (-$826B) |
| `step-up-basis-eliminate` | Tax Gains at Death (-$758B) |
| `eitc-childless-expansion` | Expand the Childless EITC ($143B) |
| `niit-expand` | Expand NIIT (-$342B) |
| `carbon-tax-50` | Carbon Tax $50/ton (-$1.88T) |

### 2.7 What stays

* **The old factories, their modes and their rows.** `cap_employer_health` and
  `eliminate_step_up` keep their typed annuals and their places among the tuned rows, with
  no page. Withdrawing them is the owner's decision.
* `biden_eitc_childless` keeps the Treasury's 2024 design, target and score.
* CBO's older employer health options stay on their own path, so no class ceiling moves.
* **Three pages with a typed annual stay as they are.** The extension of the larger
  premium tax credits is 4.5% from CBO's latest estimate of the same design and years, and
  copying CBO would turn that check into a copy. The limit on the charitable deduction has
  no published score of its own, and it needs the 2026 rules, so it belongs with the lane
  that prices itemized deductions from returns. The corporate minimum tax repeats JCT's
  own estimate.

## 3. Targets and tiers

* **`employer_health_limit_median`**, new: CBO Option 41, alternative 3, −$825.7B over
  FY2027–2036. A real-policy check.
* **`gains_at_death_no_exemption`**, new: CBO Option 47, alternative 2, −$757.5B over
  FY2027–2036. A real-policy check.
* **`eitc_childless_2021_indexed`**, new: Tax Foundation, +$143.2B over calendar
  2027–2036. A real-policy check.
* **`expand_niit`**: −250.0 → **−342.2**, CBO Option 56, FY2027–2036. It repeats a
  published score, so it stays with the tuned rows at 0.0%.
* **`carbon_tax_50`**: −1,700.0 → **−1,877.0**,
  [Tax Foundation, November 2019](https://taxfoundation.org/carbon-tax/), $50 a metric ton
  rising 5% a year, net of lower income and payroll taxes, over 2020–2029. Its 0.50 factor
  was set against the old figure, so the row leaves the tuned rows.
* The two moved targets go through the ledger, the entry in one commit and the first score
  against it in the next.
* The five figures become the list prices in Build.
* The other outside figures go into the published-estimates ledger as `pending_check`: Tax
  Foundation on the NIIT (−469.6), on a $25 carbon tax (−1,099.6) and on the corporate
  minimum tax (+360.9), and CBO on a $25 carbon tax (−980.6).

## 4. Predictions

*Computed by scratch scripts that change nothing. A difference of more than $1B is
reported as a miss.*

### 4.1 The four pages, FY2026–2035, $B (minus lowers the deficit)

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | total | before |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Employer health limit | 0 | 0 | 0 | 0 | −50.1 | −74.3 | −83.7 | −93.9 | −105.2 | −117.7 | **−524.9** | −449.5 |
| Gains at death | −27.4 | −29.2 | −31.1 | −33.1 | −35.2 | −37.4 | −39.7 | −42.2 | −44.9 | −47.8 | **−368.0** | −523.5 |
| Childless EITC | 14.1 | 14.3 | 14.4 | 14.5 | 14.6 | 14.7 | 14.8 | 14.8 | 14.9 | 14.9 | **+145.9** | +178.0 |
| NIIT | 0 | −17.9 | −33.7 | −33.5 | −33.6 | −33.5 | −34.6 | −36.0 | −37.8 | −39.7 | **−300.3** | −250.0 |

| with economic feedback and interest | after | before |
|---|--:|--:|
| Employer health limit | **−578.6** | −503.7 |
| Gains at death | **−412.0** | −586.4 |
| Childless EITC | **+164.2** | +200.4 |
| NIIT | **−338.8** | −280.9 |

"Who pays" for the childless credit covers fiscal 2026 and $14.1B, and for the NIIT fiscal
2028 and $33.7B. The other two pages have no table, as today, because no split of either
design has been published.

### 4.2 The rows

| row | model | published | gap |
|---|--:|--:|--:|
| `employer_health_limit_median` | −656.1 | −825.7 | 20.5% under |
| `gains_at_death_no_exemption` | −391.6 | −757.5 | 48.3% under |
| `eitc_childless_2021_indexed` | +146.8 | +143.2 | 2.5% over |
| `expand_niit` | −342.2 | −342.2 | 0.0%, repeated |
| `carbon_tax_50` | −1,714.8 | −1,877.0 | 8.6% under |

**The gains-at-death gap is mostly a disagreement about the size of the gains.** For
FY2026, JCT puts the tax lost to the exemption at death at $77.6B and the Treasury at
$41.1B. The calculator has $38.4B, close to the Treasury, and it was JCT that priced CBO's
option.

### 4.3 Tailor, Ask, the API and tracked bills

Nothing moves. None of them builds one of these designs unless a reader picks the
proposal by name.

### 4.4 Tiers

| reading | before | predicted after |
|---|---|---|
| Real-policy checks | 47 @ 34.8%, median 29.1%, 13 within 15, 21 within 25 | **51 @ 33.6%**, median 28.4%, 15 within 15, 24 within 25 |
| ... retired held in | 49 @ 49.6% | 53 @ 47.3%, median 29.1% |
| ... carried put back | 54 @ 34.1% | 58 @ 33.1%, median 26.9% or 27.0% |
| Tuned | 18 @ 3.7%, median 0.5%, 17 within 15 | **17 @ 3.8%**, median 0.2%, 16 within 15 |
| ... held in place | 26 @ 8.2% | 26 @ 8.5%, median 4.6% |
| Leave-one-out, option checks, every class ceiling | | **byte-identical** |
| Published targets | 108 of 111 | 112 of 114 |
| Preset badges | 10, 37, 1 | 7, 40, 1 |

The first mean falls because three of the four rows that join sit below it. That is a
change in who is counted.

### 4.5 Starting packages, by list price

| package | before | after |
|---|--:|--:|
| Deficit hawk | −7,395.0 | −7,744.7 |
| Small government | −5,500.8 | −6,177.7 |
| Egalitarian | −6,117.6 | −6,467.3 |
| Generational steward | −7,338.2 | −8,063.6 |

Growth first (−3,313.1) does not move. Small government gains the employer health limit
and loses Social Security coverage of new state and local workers. The other three keep
their proposals.

### 4.6 What I tried and did not choose

| version | result |
|---|--:|
| Employer health, premiums growing 4.5% or 5.5% a year, on CBO's years | −622.6, −689.8 |
| The same method on CBO's December 2024 option (−697.0) | −501.0, 28.1% under |
| Gains at death with no exemption but a deferral for family businesses | −196.5 |
| Childless EITC on the Census file matched to IRS totals, on Tax Foundation's years | +236.3 |
| Childless EITC, Tax Foundation's cheaper option (+80.1) | +81.6, 1.9% over |
| The carbon tax in the starting packages | three would gain it |

The matched file is left out for the reason #404 gave: matching it to tax returns removes
most of the families that file none, and a refundable credit reaches them.

## 5. Falsification

The lane has failed its own test if any of these happen, and the outturn says so rather
than adjusting anything:

1. A page, a row or a starting package is more than $1B from §4.
2. Any option check, class ceiling or leave-one-out figure moves, or any row not named in
   §3.
3. Any proposal outside the four pages moves, with or without feedback.
4. A Tailor score or a tracked bill moves.
5. An error band, or the sentence that explains why there is none, changes on a page other
   than the four.

## 6. Left for later

* **The carbon tax**, from emissions data. The present score rests on a factor set to
  reach $1.7 trillion.
* **The limit on the charitable deduction**, with the lane that prices itemized deductions
  from returns.
* **The size of gains at death.** JCT and the Treasury differ by a factor of two.
* **Self-employment income** in the Census file. Without it the calculator misses some
  people who would gain from the childless credit and gives some too much.
* **The two tuned rows that no page shows any more**, for the owner.

## 7. Outturn

*Written 2026-12-23, after the figures were exported. Nothing in the scoring was
changed after a result was seen.*

### 7.1 Registered against measured

FY2026–2035, $B, minus lowers the deficit.

| page | registered | measured | before | with feedback and interest: registered | measured |
|---|--:|--:|--:|--:|--:|
| Employer health limit | −524.9 | **−524.8** | −449.5 | −578.6 | **−578.4** |
| Gains at death | −368.0 | **−368.0** | −523.5 | −412.0 | **−411.9** |
| Childless EITC | +145.9 | **+145.9** | +178.0 | +164.2 | **+164.3** |
| NIIT | −300.3 | **−300.3** | −250.0 | −338.8 | **−338.8** |

No year of any page is more than $0.1B from §4.1. "Who pays" covers fiscal 2026 and
$14.1B for the childless credit, and fiscal 2028 and $33.7B for the NIIT, as registered.

| row | registered | measured | published | gap |
|---|--:|--:|--:|--:|
| `employer_health_limit_median` | −656.1 | −656.0 | −825.7 | 20.6% under |
| `gains_at_death_no_exemption` | −391.6 | −391.6 | −757.5 | 48.3% under |
| `eitc_childless_2021_indexed` | +146.8 | +146.8 | +143.2 | 2.5% over |
| `expand_niit` | −342.2 | −342.2 | −342.2 | 0.0%, repeated |
| `carbon_tax_50` | −1,714.8 | −1,714.8 | −1,877.0 | 8.6% under |

| tier reading | registered | measured |
|---|---|---|
| Real-policy checks | 51 @ 33.6%, median 28.4%, 15 and 24 | 51 @ 33.6%, median 28.4%, 15 and 24 |
| ... retired held in | 53 @ 47.3%, median 29.1% | 53 @ 47.3%, median 29.1% |
| ... carried put back | 58 @ 33.1%, median 26.9% or 27.0% | 58 @ 33.1%, median 27.0% |
| Tuned | 17 @ 3.8%, median 0.2%, 16 within 15 | 17 @ 3.8%, median 0.2%, 16 within 15 |
| ... held in place | 26 @ 8.5%, median 4.6% | 26 @ 8.5%, median 4.6% |
| Published targets | 112 of 114 | 112 of 114 |
| Preset badges | 7, 40, 1 | 7, 40, 1 |

The five starting packages came out as registered, to the tenth of a billion.

### 7.2 What differs from the plan

* **Chained prices come from CBO's own series.** The predictions used one of the credit's
  dollar amounts as a stand-in for it, which is why the first table is off by up to $0.2B.
* **The Treasury's figure for gains at death is $40.3B**, from its FY2027 list of tax
  breaks. §4.2 had $41.1B, from an older one. The FY2028 list came out this month, and I
  could not read the page that has this figure.
* **Tax Foundation does not say whether its ten years for the childless credit are fiscal
  or calendar.** §3 called them calendar years. The page prints 2027–2036 and no more.
* **The five-year rule for starting packages needed a second version.** The first also
  read the years of a record that holds no published figure, and it dropped the limit on
  the charitable deduction from three packages. It now reads only records with a
  published figure.
* **A fourth pair has no overlap by law**: the childless credit beside the expanded child
  credit. §2.3 named three.
* **Tax Foundation's $25 carbon tax is a different design.** It rises with prices plus one
  percent and covers more gases. Its record says so.

### 7.3 Falsification

| condition | result |
|---|---|
| 1. A page, row or starting package more than $1B from §4 | none |
| 2. An option check, class ceiling or leave-one-out figure moves, or a row not named in §3 | none. The 44 option checks are identical row by row, and leave-one-out has only the three new rows and the new `expand_niit` target, none of them in its average |
| 3. A proposal outside the four pages moves | none. The other 57 score the same, conventional and dynamic |
| 4. A Tailor score or a tracked bill moves | none. 74 Tailor requests and 14 bill provisions give the same answers as the base commit |
| 5. An error band or its explanation changes on another page | none |

### 7.4 What else had to change

* **Pages claimed matching years they did not have.** Reading the rebuilt pages showed
  that the site said a comparison was made on the published score's own terms wherever the
  calculator could match the design. For twelve pages the calculator had been run on other
  years than the published figure, and for two no years are on record. Every row now
  records the ten years its run covered, and the pages, Ask and the downloads say so. No
  score or gap moved. It is logged as ERR-2026-017.
* **Two of Ask's notes are rewritten**, the ones on capital gains and on tax breaks. The
  first cited two papers on other subjects and described settings the calculator does not
  have.
* The Methods page has an entry for the employer health limit. The audit page no longer
  says that payroll is refit for the stress test, or that most "Who pays" checks use income
  classes.
* The two corporate gap notes the owner approved with PR #406 go public with this lane.

### 7.5 What these scores do not settle

* **How much gain there is to tax at death.** For fiscal 2026 JCT puts the income tax lost
  at $77.6B, the Treasury at $40.3B and this calculator at $38.4B. That difference is as
  large as the whole 48% gap.
* **The health limit is short by a fifth.** CBO counts contributions to health savings and
  similar accounts, and pay that moves into wages would owe payroll tax. The calculator has
  neither.
* **The childless credit's 2.5% rests on one estimate.** The survey behind the score has no
  self-employment income, and that error can go either way.
* **The NIIT page is a copy.** Tax Foundation's figure for a similar change, −$469.6B, is
  37% larger than CBO's.
* **The carbon tax score is still one amount repeated ten times**, and it comes from a
  factor once set to reach $1.7 trillion. The 8.6% says little until the score is built
  from emissions.
* **Twenty-three rows run on other years than their published figure.** Running each on the
  published years would move several of them, so it needs its own registered lane.
* **The "Small government" starting package promises "no new taxes" and raises some.** It
  already ended the cap on wages that owe Social Security tax, and it now also takes the
  employer health limit. Nothing in the selector enforces the promise. The next change to
  the packages has to.
* **Two tuned rows have no page now**, `cap_employer_health` and `eliminate_step_up`.
  Withdrawing them is the owner's decision.
* **Two gap notes are drafts** and stay off the site until the owner approves them.
