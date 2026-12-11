# Lane BT2: the employer-health premium path (pre-registration)

Entered 2026-12-11, before any file of the module was opened for this lane. Owner go-ahead: "Go. Let's fix everything" (2026-12-11, thread "Improve model after CBO blind test"), on a list drawn from the CBO 2027 blind test outturn (`REVIEW_cbo_options_2027_blind.md`).

Rules shared by the four BT lanes: no constant is fitted to any target; the mechanism must be sourced; the fix is judged on the pre-registered tier's earlier-edition rows and is never tuned to a 2027 figure; a regression is reported as a regression; a blind row leaves the blind battery on the day its gap is studied to diagnose a miss or choose a fix, **whether or not a code change follows** (`blind_cbo2027.RETIRED_FROM_BLIND`); it keeps its place and its number in the original dated result (`cbo_options_2027/blind_result_2026-12-11.json`), which is archived and never recomputed, and every later reading carries its own model revision and is labelled not blind.

## Finding that prompts it
The income-tax-only cap at the 50th percentile misses by 1.3% (2022 edition), 12.8% (2024) and 40.9% (2027), always under, and CBO's stated caps rise each edition ($8,900/$21,600 in 2026; $10,000/$24,400 in 2028; $12,000/$29,100 in 2030). A miss that grows with the distance between the premium data year and the cap year suggests the premium distribution is not carried forward to the year the cap applies. **This is a hypothesis; the module has not been opened.**

## Revision 1 (2026-12-11, owner review, before the module was opened)

The quantity that matters is **dollars of premiums and covered health-account contributions above each limit**, for single and family coverage, in the years the cap applies. Two premium distributions can share a median and differ widely in the upper tail, so comparing premium growth rates alone cannot settle it. CBO's $12,000/$29,100 limits begin in 2030, are set from the 2028 premium distribution and then follow chained CPI-U; CBO/JCT also let workers change plans and employers shift compensation into taxable wages. The widening sequence 1.3%, 12.8%, 40.9% motivates the test and cannot identify the cause.

## Step 1: measurement

For each edition (2022, 2024, 2026 volumes): the premium survey year, the reference year for the percentile, the first tax year, and the amount above the limit for single and for family coverage. The path of premiums and the path of the cap are shown separately.

## Step 2: one controlled change

Hold the policy and the fiscal window fixed and change **only** the projection of premiums. Distinguish the mechanical increase in the exposed base from changes in coverage and effective tax rates.

## Closing rule

If the distribution already reaches the correct year, the hypothesis is refuted and **BT2 closes**. A new hypothesis about dispersion or wage substitution belongs in a later lane with its own pre-registration.

## Rows that could move

`cbo2023_opt6_employer_health_income_only` (1.3%), `cbo_opt56_employer_health_income_only` (12.8%), and `derived`-mode employer-health figures. The app default is `reported`, so no shipped preset should move (falsification test). If step 2 ships, the 2022 row is expected to get **worse** (registered regression); no point predictions.

## Blind rows leaving the battery
`cbo2027_opt41_employer_health_income_only`.

## Outturn
To be appended.
