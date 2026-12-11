# Lane BT2: the employer-health premium path (pre-registration)

Entered 2026-12-11, before any file of the module was opened for this lane. Owner go-ahead: "Go. Let's fix everything" (2026-12-11, thread "Improve model after CBO blind test"), on a list drawn from the CBO 2027 blind test outturn (`REVIEW_cbo_options_2027_blind.md`).

Rules shared by the four BT lanes: no constant is fitted to any target; the mechanism must be sourced; the fix is judged on the pre-registered tier's earlier-edition rows and is never tuned to a 2027 figure; a regression is reported as a regression; the blind rows named below leave the blind battery under `sealed.py` rule 3 when the lane opens (their blind readings stay published, and their post-fix readings are shown beside them, labelled not blind).

## Finding that prompts it
The income-tax-only cap at the 50th percentile misses by 1.3% (2022 edition), 12.8% (2024) and 40.9% (2027), always under, and CBO's stated caps rise each edition ($8,900/$21,600 in 2026; $10,000/$24,400 in 2028; $12,000/$29,100 in 2030). A miss that grows with the distance between the premium data year and the cap year suggests the premium distribution is not carried forward to the year the cap applies. **This is a hypothesis; the module has not been opened.**

## Mechanism to build
First measure: does the excess-over-cap share use a premium distribution in the cap's own year? If not, carry the distribution forward on a published premium growth path (CBO's or the National Health Expenditure projections), sourced and vintage-matched. No parameter is fitted. If the distribution is already indexed, the hypothesis is refuted, the lane says so and stops.

## Rows that will move
`cbo2023_opt6_employer_health_income_only`, `cbo_opt56_employer_health_income_only` (tax-expenditure class, 2 rows, 7.1%), and the Tailor/preset employer-health cap figures in `derived` mode. The app default is `reported`, so no shipped preset should move (falsification test).

## Predictions
- If the hypothesis holds, the 2024 row improves and the 2022 row (1.3%) gets **worse**, because its cap year is closest to the data year and its small error is partly cancellation. Registered regression.
- No point prediction for either row.

## Blind rows leaving the battery
`cbo2027_opt41_employer_health_income_only`.

## Outturn
To be appended.
