# Lane BT1: what the gains-at-death inputs measure (pre-registration)

Entered 2026-12-11, before any file of the module was opened for this lane. Owner go-ahead: "Go. Let's fix everything" (2026-12-11, thread "Improve model after CBO blind test"), on a list drawn from the CBO 2027 blind test outturn (`REVIEW_cbo_options_2027_blind.md`).

Rules shared by the four BT lanes: no constant is fitted to any target; the mechanism must be sourced; the fix is judged on the pre-registered tier's earlier-edition rows and is never tuned to a 2027 figure; a regression is reported as a regression; a blind row leaves the blind battery on the day its gap is studied to diagnose a miss or choose a fix, **whether or not a code change follows** (`blind_cbo2027.RETIRED_FROM_BLIND`); it keeps its place and its number in the original dated result (`cbo_options_2027/blind_result_2026-12-11.json`), which is archived and never recomputed, and every later reading carries its own model revision and is labelled not blind.

## Finding that prompts it
`cbo2027_opt47_gains_at_death` read 48.3% under CBO (-$391.6B against -$757.5B); its 2024 sibling `cbo_opt51_gains_at_death` is 35.5% under. Same direction in two editions. Lane H5 (`HSC_h5_decedent_headcount.md`) corrected the decedent count and named the other half: the level ($196.2B in 2025) comes from Poterba and Weisbenner's estate flow, which implies a death exit of 0.372% of the accrued-gains stock where `death_exit_rate()` prices the stock's exit at 2.647%, a factor of 7.1.

## Revision 1 (2026-12-11, owner review, before any module file was opened)

The first draft proposed deriving the level from the stock times `death_exit_rate()`. The owner's review points out, from H5's own findings 2 and 3 and section 8.8, that this would be mechanical: the estate-flow estimate covers **non-spousal transfers**, the 2.647% rate is **wealth-weighted mortality**, and dollar-weighted exit, individual deaths, household deaths and taxable transfers have different denominators. The 7.1 ratio measures a disagreement between two constructions. It is a reason to investigate and supplies no estimate of additional taxable gains.

## Step 1: one reconciliation table, and no model change

In this order, each line stating whether it counts people, households or dollars:

1. the stock of unrealized gains in covered taxable assets;
2. annual gains passing at death, with mortality weights appropriate to the holders of those gains;
3. spousal transfers;
4. other exclusions or deferrals under the particular proposal;
5. taxable gains;
6. receipts.

The table shows where the estate-size gain share enters, because applying it again to a stock already measured in gains would double count. Independent checks on the flow: Treasury's published method (Survey of Consumer Finances asset and basis data combined with mortality by age) and the SCF estimates under alternative spousal assumptions (NBER WP 22778, figure 18), which show how much depends on which spouse's death is counted.

## Step 2: a candidate, only if step 1 yields a sourced, economically consistent taxable flow

Judged on `cbo_opt51_gains_at_death`, the two Treasury designs and **annual timing**: H5 finding 6 reports that the Treasury row within 1.8% over ten years books about zero in FY2022-24 against Treasury's $66B, then $316.2B against $256.5B in the next seven. That split is published beside the old and new totals. The rate-only `ltcg_qdiv` rows must not move (the pre-registered check that a death-only change stayed confined).

## Predictions

- No point prediction until the table exists.
- If a candidate ships, `biden_capital_gains_39` (27.0% over) and `treasury ... .v2` (1.8%, two errors cancelling) are expected to get **worse**; both registered as regressions.
- **If no economically consistent taxable flow can be sourced, the lane stops with the table and the reasons. That is a good outcome, not a failure.**

## Blind rows leaving the battery
`cbo2027_opt47_gains_at_death`.

## Outturn

### Step 1, 2026-12-11: the table, and a documented stop

No module file changed. `scripts/gains_at_death_reconciliation.py` prints every figure below and `tests/test_gains_at_death_reconciliation.py` pins them. `cbo2027_opt47_gains_at_death` left the blind battery today under the lane's own rule; its 48.3% stays in the archived result.

**What each line counts, 2025.**

| Step | Estate-flow construction (what the score uses) | Stock times mortality | Unit and coverage |
|---|--:|--:|---|
| 1. Stock of accrued gains | $52,768B | $52,768B | Dollars. 30.9% of all DFA household net worth, $170,593B. The 30.9% is Avery, Grodzicki and Moore's gain share **of estates by size**, laid over living households by wealth group, so the estate-size gain share has already entered here. It covers every asset in net worth, retirement accounts and residences included, so it is wider than "covered taxable assets". |
| 2. Wealth passing at death | $545B (0.320% of net worth) | $4,515B (2.647%) | Left: dollars of estates that do **not** go to a surviving spouse, 1998 SCF (Poterba and Weisbenner, Table 8). Right: dollars of whole-household wealth where the **reference person** dies, population life table, whether or not a spouse survives. |
| 2. Gains passing at death | $196.2B (36% of those estates) | $1,396.7B (30.9% of that wealth) | Dollars. The gain share is applied once on each side. In `_decedent_template` the size-graded share only spreads the left-hand level across estate sizes and is renormalised to it, so it does not enter the level twice. Applying it to the right-hand flow would double count. |
| 3. Spousal transfers | already out | still in | The left side never contained them. The right side counts a couple's whole wealth at the first death. |
| 4. Other exclusions (residence, charity, family business, per-donor amount) | applied by estate size | not built | Shares of gains, read at each estate's own size; decedents are **households**, 3,384,194 a year. |
| 5, 6. Taxable gains and receipts | what the rows score | not built | `cbo_opt51` 35.5% under, `cbo2027_opt47` 48.3% under. |

The ratio of the two flows is **7.12**, and the table shows it compares different things at step 2: non-spousal estates against all household wealth where the head dies, a 1998 survey against a 2022 life table laid over 2024 wealth, and no allowance on the right for the lower mortality of wealth holders.

**A spousal exclusion defers, it does not exempt.** Under CBO's and Treasury's designs a surviving spouse takes the decedent's basis, so the gain is taxed at the second death. A steady-state flow at last deaths therefore already carries most of what the first deaths skipped. The spousal convention cannot by itself explain a large multiple between a non-spousal flow and an all-deaths flow; it mostly moves the timing.

**Outside check: Treasury's own method (Office of Tax Analysis, 2014, pp. 1-2).** Treasury assigns 2010 SCF portfolios of living families to CDC deaths by age, with average net worth adjusted for married decedents.

| 2010 deaths | Treasury | Module, estate flow, carried back to 2010 | Module, stock times mortality, carried back |
|---|--:|--:|--:|
| Net worth of decedents | $800B for the 1.391M aged 75 and over ($575,126 each) | $234B, all ages | $1,938B, all ages |
| Unrealized gains | $255B for 75 and over (31.9% of net worth; 52.9% of it residences) | $84B, all ages, residences included | $599B |
| Taxable gains outside residences, all ages | $194B ($27.2B of tax expenditure at Treasury's 14% rate) | not separable without the residence share in aggregate | not built |

Treasury's flow sits **between** the two constructions. Its net worth for decedents aged 75 and over alone is 3.4 times the module's estate flow for all ages, and less than half the stock-times-mortality figure. Its gain share of 31.9% agrees with both of the module's shares (36% and 30.9%), so the disagreement is in the **wealth passing at death**, not in how much of it is gain. Treasury's figure is a tax-expenditure concept: step-up applies at a first death too, so it should exceed a non-spousal flow, but by well under 3.4 times.

Treasury's later publications do not settle the level either. The 2014 paper projected the expenditure at $99.2B for 2024 after moving from estate-tax returns to the SCF, which doubled it; Treasury's FY2026 table prints $41.1B, and JCT's prints $72.5B (`planning/memos/GAINS_AT_DEATH_LEVEL.md`).

**What the table establishes.**

1. The estate-flow level is probably low. Treasury's method on a survey twelve years newer gives several times as much wealth passing at death, and both `cbo_opt51` and the 2027 row sit under their targets.
2. The stock-times-mortality level is too high as a taxable flow: it uses a population life table for wealth holders and counts couples' whole wealth at the first death.
3. The gain share is not the problem. Three sources agree on roughly a third.
4. Neither construction can be corrected to a sourced taxable flow from what the repository holds. That needs wealth by age and marital status with basis (the SCF 2022 extract), a mortality table for wealth holders, and a rule for couples. None of the three is in the repository.

**Stop, as registered.** No candidate is proposed. The level stays at Poterba and Weisbenner's flow, and no prediction is entered for the Treasury rows.

**Not read.** NBER working paper 22778, figure 18 (SCF estimates under alternative spousal assumptions): nber.org is blocked from this environment and its site returned an outage notice through the fetch tool on 2026-12-11. The Survey of Consumer Finances extract: federalreserve.gov is blocked. Both are owner-fetch items.

**What would reopen the lane.** The SCF 2022 summary extract vendored with a checksum; a rebuild of Treasury's method on it (deaths by age and marital status, couples' wealth split at the first death and carried to the second); a wealth-holder mortality adjustment from a named source; then a pre-registered candidate judged on `cbo_opt51`, the two Treasury designs and the annual path (FY2022-24 about zero against Treasury's $66.0B, then $316.2B against $256.5B), with the rate-only rows required not to move.
