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
To be appended.
