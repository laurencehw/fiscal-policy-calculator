# Lane BT3: the base at the top on the February 2026 baseline (pre-registration)

Entered 2026-12-11, before any file of the module was opened for this lane. Owner go-ahead: "Go. Let's fix everything" (2026-12-11, thread "Improve model after CBO blind test"), on a list drawn from the CBO 2027 blind test outturn (`REVIEW_cbo_options_2027_blind.md`).

Rules shared by the four BT lanes: no constant is fitted to any target; the mechanism must be sourced; the fix is judged on the pre-registered tier's earlier-edition rows and is never tuned to a 2027 figure; a regression is reported as a regression; the blind rows named below leave the blind battery under `sealed.py` rule 3 when the lane opens (their blind readings stay published, and their post-fix readings are shown beside them, labelled not blind).

## Finding that prompts it
Three blind rows under-predict in the same direction: LTCG/QDIV +2pp 19.8% (the 2024 sibling is 10.5%), top two brackets 16.7%, top four 12.8%; all rates is 2.5%. The error rises with the threshold, which points at the growth of the top of the base, not at the rate mechanism. **Hypothesis only.**

## What the lane does
Diagnosis first, and it may end there. (1) Compare the realizations path the module projects on `cbo_feb_2026` with CBO's own published realizations projection for that vintage (`US-CBO/cbo-data` revenue detail). (2) Compare the generic path's income above bracket 6 with CBO's published individual-income-tax detail. A change ships only if a published CBO series replaces a module extrapolation one for one. No elasticity, share or growth rate is tuned.

## Rows that could move
The four `ltcg_qdiv` rows, the `top2`/`top4` rows and `biden_high_income_tax`; presets through the same bases, with a Decision 6 caption if any moves.

## Predictions
- If CBO's 2026 realizations path is above the module's, the 2027 LTCG row improves and the three earlier-edition rows do not move (they read earlier vintages). If they move, the change did something else.
- No prediction for the bracket rows until step (2) is measured.

## Blind rows leaving the battery (only if a change ships)
`cbo2027_opt45_ltcg_qdiv_2pp`, `cbo2027_opt37_top2_brackets_2pp`, `cbo2027_opt37_top4_brackets_2pp`.

## Outturn
To be appended.
