# Lane REVIEW-TCJA-scope: price the 2017-law extension on what it covers

*Pre-registered 2026-12-23 against `claude/social-security-cap-scores` @
`604370d4` (PR #401), in this lane's first commit, before `fiscal_model/tcja.py`,
the scenarios, the target ledger or the tier rule were edited. The outturn is
appended at the end, in the last commit.*

## 1. What is wrong today

The proposal page says extending the 2017 tax law's individual provisions costs
**$4,581.9B** over FY2026–2035 and that CBO's figure is $4.6 trillion. CBO's
$4.6 trillion (publication 60114, May 2024, Table 2) is the sum of four things,
and the calculator covers two of them:

| CBO's Table 2, FY2025–2034 | $B | in the calculator? |
|---|--:|---|
| Individual income tax provisions | 3,256 | yes |
| Estate and gift tax exemption | 167 | yes |
| Business provisions (bonus depreciation 378, other 172) | 550 | no |
| Interest on the extra debt (467 + 22 + 91 + 25) | 605 | no, no other proposal's score has it |
| **Total** | **4,578** | |

The module holds eight typed-in costs, none with a source, and one factor (1.77)
that scales their sum to $4.6 trillion. So interest and business provisions are
spread over the rate cuts, the standard deduction, the child credit and the
rest. On the same scope CBO's figure is **$3,423B**, and the score is a third
too high.

The parts are wrong in different directions, because one factor cannot fix eight
guesses. Against the Joint Committee on Taxation's line items for the July 2025
law they miss by 6% to 78%.

| proposal | the score today | the comparison beside it |
|---|--:|---|
| Extend everything (`tcja-full-extension`) | +$4,581.9B | $4,600B, wrong scope |
| Extend everything except the SALT cap (`tcja-extension-no-salt-cap`) | +$6,494.5B | $5,700B, which is this repository's own arithmetic |
| Extend the rate cuts only (`tcja-rates-only`) | +$3,114.7B | $2,158.7B, right scope, 44% apart |

**Disclosure.** Nothing here is a blind test. I read every published figure
below, worked out the paths in §2 and computed the figures in §4 before writing
this.

## 2. The mechanism, fixed here

### 2.1 The calculator repeats the published amounts

CBO and JCT published what extending each part of the law costs. This lane
carries those amounts, by part and by year, and says so on the page. It does not
calculate them. The alternatives:

* **Lower the factor to about 1.50.** The total would be right and the parts
  would still be unsourced guesses.
* **Calculate each part from the household file.** This is the better answer and
  a much larger lane. The household file has too many itemizers (77.7M against
  CBO's 15.3M), which the standard deduction, the SALT limit and the personal
  exemption all depend on. §6 records what it needs.

Sources, transcribed to `fiscal_model/data_files/tcja/`:

* CBO publication 60114, Table 2 (report p. 5): the individual provisions and
  the estate provision for each fiscal year 2025–2034, with the five-year and
  ten-year subtotals. Change in the primary deficit, relative to CBO's February
  2024 baseline, no economic feedback, refundable-credit outlays included. JCT
  made the estimates.
* CRS R48286, Table 1 (p. 2), which prints CBO's supplemental data for
  the major provisions: totals for FY2025–2029 and FY2025–2034.

### 2.2 From two totals to a path

CRS prints two totals for each part. Each part's share of CBO's individual path
is a straight line in the year, `share_p(t) = a_p + b_p · (t − 2025)`, with `a`
and `b` set so that both printed totals come back exactly. Whatever is left is
"other individual provisions" ($32B of $3,256B). The parts therefore add to
CBO's path every year. The estate provision uses its own printed path.

JCT's year-by-year amounts for the July 2025 law are not used for the shape.
They put 2026 at about 60% of 2027 where CBO's 2024 path has 40%, so the
difference would land in "other provisions". They serve as a check: JCT has the
rate cuts at $249.8B in FY2030 and this path has $247.9B.

### 2.3 After FY2034

CBO's table stops at FY2034 and the app's window ends in FY2035. Each path
grows on at its average rate over FY2031–2034: 3.9% for the individual
provisions and 6.0% for the estate provision. Shares stay at their FY2034 values.

### 2.4 The SALT cap

The published row is the net change in itemized deductions, −$1,244.3B, most of
it the $10,000 SALT cap. CBO and CRS do not split it. So:

* "Everything except the SALT cap" is the full extension plus the calculator's
  own cost of lifting a permanent $10,000 cap, which is the score behind
  `repeal_salt_cap` (+$1,169.0B published, 1% apart).
* In a partial build, the SALT switch turns the whole itemized row on or off.

### 2.5 What stays out

* **Behavior.** JCT's amounts already include people's responses. The offset
  stays zero, and the page says why.
* **The baseline.** The amounts are relative to CBO's February 2024 baseline and
  are not moved to February 2026.
* **Enactment.** CBO books $7B in FY2025 because it assumes enactment in October
  2024. The proposal starts in FY2026, so that $7B is left out.

### 2.6 What goes

The eight typed costs, the 1.77 factor, `dynamic_offset_pct`,
`get_tcja_component_summary` and `estimate_tcja_extension_cost`. The last two
have no caller. The engine's special case for this policy goes too: the module
answers by year through `Policy.scores_by_year()`, as capital gains and the
temporary deductions do.

## 3. Targets and tiers

### 3.1 The three proposals

* `tcja_full_extension`: $4,600B is superseded by CBO's **$3,423B**, scored on
  FY2025–2034. It is the sum of two printed rows, 3,256 and 167. The repository
  does not normally add rows to make a target. Here the two rows are separate
  provisions in one table, and together they are exactly what the module covers.
* `tcja_no_salt_cap`: $5,700B (this repository's own arithmetic) is superseded by
  the Committee for a Responsible Federal Budget's **$5,100B** for "Extend except
  SALT cap", FY2026–2035, primary deficit, individual and estate provisions
  (<https://www.crfb.org/blogs/salt-cap-expiration-could-be-costly-mistake>). Lane
  H9 found this figure in September and left it, because it sat on CRFB's $3.9
  trillion base while the full extension was scored against $4.6 trillion. With
  the scope corrected, the two bases agree: this lane's full extension is
  $3,893B on CRFB's window. So the reason to leave it is gone, and its entry in
  `EXAMINED_NOT_REVISED` goes with it.
* `tcja_rates_only`: $2,158.7B stays, scored on FY2025–2034.

### 3.2 A copied amount is not a test

Once the module repeats a published estimate, comparing it with a published
estimate says nothing about the calculator. A runner says so with
`carried_from_published`, and such a row reports as **Tuned (not a test)**
whatever happened to its target. The usual rule, that a revised target takes a
row out of Tuned, does not fit: the old constant was fitted to the old figure,
but a carried amount comes from the new document.

### 3.3 The July 2025 law's line items

Eight rows compare this module's parts with JCT's line items (JCX-35-25). The
rule, set before any of them is scored again:

> A row is priced by the module that owns the provision when that module can
> already express the enacted design. Otherwise it keeps the amount CBO and JCT
> published in 2024 and stops being a test.

* **AMT exemption**: `amt.create_pl119_21_amt` holds the enacted exemption,
  thresholds and phase-out rate. Stays a test.
* **SALT cap**: the tax-expenditure module holds the enacted cap by year. The
  row becomes the enacted cap against no cap. Stays a test.
* **Rates, standard deduction, personal exemptions, child credit, business
  income deduction, estate exemption**: no module can express the enacted
  version today. Carried, so Tuned.

No row is deleted. The reports also print the real-policy tier with the seven
departing rows put back at the errors they carried on the day they left.

## 4. Predictions

*Computed by a scratch script from the published tables; it changes nothing. A
difference of more than $1B is reported as a miss.*

### 4.1 The parts, $B

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | 2026–35 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Rate cuts | 97.4 | 243.9 | 235.3 | 241.2 | 247.9 | 256.5 | 267.1 | 277.7 | 287.7 | 298.9 | 2,453.6 |
| Standard deduction | 55.5 | 139.6 | 135.1 | 139.1 | 143.4 | 149.0 | 155.7 | 162.5 | 168.9 | 175.5 | 1,424.2 |
| Personal exemptions | −80.3 | −199.5 | −190.9 | −194.2 | −197.9 | −203.1 | −209.8 | −216.3 | −222.1 | −230.8 | −1,945.0 |
| Itemized deductions | −52.5 | −133.4 | −130.7 | −136.1 | −142.0 | −149.1 | −157.6 | −166.2 | −174.6 | −181.4 | −1,423.6 |
| Child credit | 36.6 | 89.6 | 84.6 | 84.9 | 85.3 | 86.2 | 87.7 | 89.0 | 89.9 | 93.4 | 827.2 |
| Business income deduction | 31.4 | 78.4 | 75.3 | 76.9 | 78.7 | 81.1 | 84.1 | 87.1 | 89.9 | 93.4 | 776.3 |
| AMT exemption | 51.4 | 134.2 | 134.8 | 143.8 | 153.4 | 164.6 | 177.5 | 191.0 | 204.4 | 212.3 | 1,567.4 |
| Estate exemption | 3.0 | 15.0 | 17.0 | 18.0 | 20.0 | 21.0 | 22.0 | 24.0 | 25.0 | 26.5 | 191.5 |
| Other individual provisions | 7.5 | 15.3 | 11.5 | 8.4 | 5.2 | 1.8 | −1.8 | −5.7 | −10.0 | −10.3 | 21.8 |
| **Total** | **150.0** | **383.0** | **372.0** | **382.0** | **394.0** | **408.0** | **425.0** | **443.0** | **459.0** | **477.4** | **3,893.4** |

### 4.2 The proposals, FY2026–2035

| proposal | before | after | change | check |
|---|--:|--:|--:|---|
| Extend everything | +$4,581.9B | **+$3,893.4B** | −15.0% | Treasury's Office of Tax Analysis, January 2025: $4,154B, same years (6.3% above) |
| Extend everything except the SALT cap | +$6,494.5B | **+$5,049.0B** | −22.3% | CRFB $5.1 trillion |
| Extend the rate cuts only | +$3,114.7B | **+$2,453.6B** | −21.2% | the household file gives $257.2B for the rates alone at 2023 incomes, against $243.9B here for FY2027 |

All three stop growing smoothly from the first year: FY2026 holds nine months of
2026 withholding but almost none of the refunds and final payments, so it is
$150B against $383B in FY2027. The "Who pays" tables move to FY2027, the first
full year.

No other proposal moves.

### 4.3 The validation rows

| row | before | after | published | gap | tier |
|---|--:|--:|--:|--:|---|
| `tcja_full_extension` | 4,581.9 | 3,416.0 | 3,423.0 | 0.2% under | Tuned |
| `tcja_no_salt_cap` | 6,494.5 | 5,049.0 | 5,100.0 | 1.0% under | Tuned |
| `tcja_rates_only` | 3,114.7 | 2,154.7 | 2,158.7 | 0.2% under | Tuned |
| July 2025 law: rates | 2,752.8 | 2,154.7 | 2,193.4 | 1.8% under | Tuned |
| ... standard deduction | 1,078.9 | 1,248.7 | 1,424.7 | 12.3% under | Tuned |
| ... personal exemptions | −989.0 | −1,714.2 | −1,807.1 | 5.1% short | Tuned |
| ... child credit | 863.3 | 733.8 | 816.8 | 10.2% under | Tuned |
| ... business income deduction | 1,123.9 | 682.9 | 736.5 | 7.3% under | Tuned |
| ... estate exemption | 195.2 | 165.0 | 211.7 | 22.1% under | Tuned |
| ... AMT exemption | 719.3 | 695.0 | 1,362.8 | 49.0% under | real-policy check |
| ... SALT cap | −1,685.8 | −645.6 | −946.2 | 31.8% short | real-policy check |

The six carried rows compare CBO's 2024 estimate of a plain extension with JCT's
2025 estimate of a more generous one. The AMT row gets a little worse.

### 4.4 Tiers

| reading | before | predicted after |
|---|---|---|
| Tuned | 12 @ 1.7%, median 0.2%, 12 within 15 | **19 @ 3.5%**, median 0.2%, 18 within 15 |
| ... held in place | 22 @ 10.3%, 18 within 15 | 28 @ 8.1%, 24 within 15 |
| Real-policy checks | 47 @ 35.7%, median 28.4%, 14 within 15, 21 within 25 | **40 @ 35.7%**, median 28.7%, 12 within 15, 18 within 25 |
| ... the seven rows put back | | 47 @ 34.8% |
| ... retired held in | 49 @ 50.5% | 42 @ 52.9% |
| Option checks (44 rows) and every class ceiling | 11.5% | **byte-identical** |
| Leave-one-out | 19 @ 32.2% | **byte-identical** |

The real-policy mean stays at 35.7% by coincidence. On the 40 rows that remain,
it falls from 36.8%, all of it the SALT row. The seven that leave averaged 29.4%,
below the tier's mean, so moving them flatters nothing.

Published targets go 101 → 102 of 105, because the no-SALT-cap row now has an
outside figure.

## 5. Falsification

The lane has failed its own test if any of these happen, and the outturn says so
rather than adjusting anything:

1. A proposal or a row is more than $1B from §4.
2. Any option check, any class ceiling, leave-one-out or any proposal outside
   these three moves.
3. Any of the seven published distribution tables moves.
4. The parts do not add to CBO's printed path in every year, or a part misses
   either of its printed totals by more than the rounding of the table.

## 6. Left for later: calculating the parts

The six carried rows become tests again when the calculator prices them itself:

* **Child credit.** `credits_microdata.py` has the engine. It needs the enacted
  $2,200 credit, indexed, with its refundable limit.
* **Estate.** `estate.py` in its derived mode needs an exemption schedule that
  starts at $15 million in 2026.
* **Rates, standard deduction and personal exemptions.** The household file can
  run the rates today. The other two depend on who itemizes.
* **Business income deduction.** No business-income data by household.

The stand-alone "AMT: Extend TCJA Relief" proposal still scores $450B, tuned to
a superseded figure, beside the $1,567.4B this lane carries for the same
provision. It belongs to the AMT module and is not touched here.

## Outturn

*Appended 2026-12-23. The targets were entered in `b2f91db8` and first scored in
`15a78df8`.*

### 1. What was registered, and what came out

Every figure in §4.1 to §4.4 came out as printed there, to the last decimal
shown.

| | registered | measured |
|---|--:|--:|
| Extend everything, FY2026–2035 | +$3,893.4B | **+$3,893.4B** |
| Extend everything except the SALT cap | +$5,049.0B | **+$5,049.0B** |
| Extend the rate cuts only | +$2,453.6B | **+$2,453.6B** |
| The eleven comparison rows | §4.3 | equal to one decimal |
| Tuned | 19 @ 3.5% | **19 @ 3.5%** |
| ... held in place | 28 @ 8.1% | 28 @ 8.1% |
| Real-policy checks | 40 @ 35.7% | **40 @ 35.7%** |
| ... the seven rows put back | 47 @ 34.8% | 47 @ 34.8% |
| ... retired held in | 42 @ 52.9% | 42 @ 52.9% |
| Published targets | 102 of 105 | 102 of 105 |

### 2. The falsification list

1. No proposal and no row is more than $0.1B from §4.
2. The 44 option checks have the same scores and errors as before, so every class
   and every ceiling does too. `run_loo.py --donor-matrix` prints the same bytes.
   Among the exported proposals only these three moved.
3. The seven distribution tables read what they read before, 0.00 to 5.65
   points. §4 says why that is worth less than it sounds.
4. The parts add to CBO's printed path in every year, and each comes back to
   both totals CRS prints. `tests/test_tcja_published_amounts.py` holds both.

### 3. The AMT gap

The AMT row is the largest gap left (49.0% under JCT), so I looked for its cause
with the household file. The order in which JCT adds the provisions probably
explains it. If all of the 2017 law had ended, the older AMT would raise $12.0B
a year on 3.0 million returns, and the enacted relief is worth $11.3B. With the
2017 rates already in place the older AMT raises $85.2B on 9.7 million returns,
and the same relief is worth $82.8B. The order is worth about $71B a year. The
gap to JCT is $74B a year.

JCT's own tables show the same pattern for 2019
([JCX-10-19](https://www.jct.gov/CMSPages/GetFile.aspx?guid=b7441bb5-d3b6-40bb-be8e-46992abedfa8),
Tables 4 and 5). Going back to the older AMT alone, with the 2017 rates still in
place, raises $38.6B. Going back on both raises $204.0B, which is only $5.6B more
than going back on the rates alone.

This is a check of direction and rough size only. The file's own figure for the
older AMT with everything expired is about a sixth of the Tax Policy Center's
($71.6B on 7.6 million returns in 2026), so its levels are too low. The public
note says "probably" for that reason and gives no figures.

### 4. The split under two "Who pays" tables has no source

The tables for the full extension and the no-SALT-cap version split the total
with fixed shares. Their code comment credits CBO publications 54796 and 60007,
and from it I wrote a note under the tables in PR #399 that credited CBO's
published table. I have now looked both up. The number 54796 belongs to a 2018
budget option about taxing veterans' disability payments, and 60007 is a cost
estimate for a land exchange. The tables now say that I could not trace the
shares to a published table.

The same file backs the "seven published distribution tables" that this
repository checks itself against. I then opened every source it cites. Four are
documents about something else, one cannot be found, and one is the right
document with different figures. The seventh, CBO's table for the July 2025 law,
is real, and its figures still need checking against CBO's workbook. That is why
item 3 above is weak evidence. The next lane withdraws the tables that cannot be
traced and enters published ones.

### 5. Changed beyond the scores

* **Gap notes.** Five approved notes explained rows that no longer test
  anything, so they are gone. The AMT, SALT and estate notes are rewritten and
  wait for the owner's approval.
* **Outside estimates.** Penn Wharton's $3,388B covers what the calculator now
  covers, so its scope difference is gone and CBO's $4,600B has gained one. CBO's
  $3,423B, Treasury's $4,154B and CRFB's $3.9 and $5.1 trillion are entered as
  `pending_check`, so they stay off the site until the owner has read them.
* **Ask's notes.** Ten used the old figures or described the 2017 provisions as
  due to expire. `tests/test_knowledge_figures.py` now ties the calculator
  figures in the notes to the engine.
* **Classroom.** The 2017-law assignment asked students to match $4.6 trillion.
  It now asks them to take interest and the business provisions out of it.
* **Source names.** The two proposals compared with CRS report R48286 name the
  Congressional Research Service. The table number and what CRS repeats moved to
  the note.

### 6. Left for later

* **Calculating the parts**, as §6 of the pre-registration says.
* **The bill tracker** would score a bill read as extending the 2017 law against
  the law before July 2025. No tracked bill is read that way today.
