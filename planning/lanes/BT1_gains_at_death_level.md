# Lane BT1: the gains-at-death level (pre-registration)

Entered 2026-12-11, before any file of the module was opened for this lane. Owner go-ahead: "Go. Let's fix everything" (2026-12-11, thread "Improve model after CBO blind test"), on a list drawn from the CBO 2027 blind test outturn (`REVIEW_cbo_options_2027_blind.md`).

Rules shared by the four BT lanes: no constant is fitted to any target; the mechanism must be sourced; the fix is judged on the pre-registered tier's earlier-edition rows and is never tuned to a 2027 figure; a regression is reported as a regression; the blind rows named below leave the blind battery under `sealed.py` rule 3 when the lane opens (their blind readings stay published, and their post-fix readings are shown beside them, labelled not blind).

## Finding that prompts it
`cbo2027_opt47_gains_at_death` read 48.3% under CBO (-$391.6B against -$757.5B); its 2024 sibling `cbo_opt51_gains_at_death` is 35.5% under. Same direction in two editions. Lane H5 (`HSC_h5_decedent_headcount.md`) corrected the decedent count and named the other half: the level ($196.2B in 2025) comes from Poterba and Weisbenner's estate flow, which implies a death exit of 0.372% of the accrued-gains stock where `death_exit_rate()` prices the stock's exit at 2.647%, a factor of 7.1.

## Mechanism to build
Derive the level of gains at death from the module's own accrued-gains stock and its own mortality-weighted exit rate, with the unrealized-gain share by estate size already in the tree, so count and level come from one source. No new fitted constant. If the consistent level cannot be sourced without a free parameter, the lane stops and says so.

## Rows that will move (all capital gains)
`cbo_opt51_gains_at_death` (35.5%), `biden_capital_gains_39` (27.0% over), `treasury_capgains_39_plus_stepup_elim.v2` (1.8%), and Tailor step-up shapes. `ltcg_qdiv` rows must not move (falsification test).

## Predictions
- The level rises. `cbo_opt51` moves toward CBO; I do not predict it lands inside 15%, because a 7.1x level with the carve-outs unchanged may overshoot.
- `biden_capital_gains_39` gets **worse** (it is already over). `treasury ... .v2` gets **worse**: H5 said its 1.8% is not a measurement. Both are registered regressions.
- If the class mean (14.1%) rises, that is reported and nothing is tuned. If the consistent level overshoots CBO's option by more than the current undershoot, the lane ships nothing to the app default and records the result.

## Blind rows leaving the battery
`cbo2027_opt47_gains_at_death`.

## Outturn
To be appended.
