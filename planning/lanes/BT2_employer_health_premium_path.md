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

### 2026-12-11: measured, hypothesis refuted, lane closed

No module file changed and no score moved. `scripts/employer_health_above_cap.py` prints every figure and `tests/test_employer_health_above_cap.py` pins them. `cbo2027_opt41_employer_health_income_only` left the blind battery today; its 40.9% stays in the archived result.

**Step 1. Where CBO's limit sits in the module's premium distribution, first year of the limit.** CBO calls each limit the 50th percentile of premiums. The module grows KFF's 2024 means at 4.0% a year.

| Edition | First year | Tier | CBO limit | Module median | Limit sits at | Dollars above, per policy | Premium dollars above both limits |
|---|--:|---|--:|--:|--:|--:|--:|
| 2022 volume | 2026 | single | $8,900 | $9,092 | 48% | $1,734 | 24.5% |
| | | family | $21,600 | $25,836 | 31% | $7,403 | |
| 2024 volume | 2028 | single | $10,000 | $9,834 | 52% | $1,687 | 22.4% |
| | | family | $24,400 | $27,944 | 36% | $7,317 | |
| 2026 volume | 2030 | single | $12,000 | $10,637 | 63% | $1,325 | 17.5% |
| | | family | $29,100 | $30,225 | 46% | $6,311 | |

CBO's own stated medians grew 6.0% (single) and 6.3% (family) a year between the 2022 and 2024 volumes and 9.5% and 9.2% between the 2024 and 2026 volumes. The module's 4.0% falls behind, so the same "50th percentile" design reaches fewer premium dollars in each later edition: 24.5%, 22.4%, 17.5%. The family tier was never at the median; the module's family premium ran 15% to 20% above CBO's stated median in the first two editions.

**Step 2. One controlled reading: only the premium level changes.** Each tier's median in the first cap year is set to the limit CBO's text calls the median; shape, growth, policy and window are untouched.

| Edition | Published | Module | Gap | Controlled reading | Gap |
|---|--:|--:|--:|--:|--:|
| 2022 volume | -$651.4B | -$659.9B | 1.3% high | -$486.0B | 25.4% low |
| 2024 volume | -$697.0B | -$608.1B | 12.8% low | -$487.3B | 30.1% low |
| 2026 volume | -$825.7B | -$488.3B | 40.9% low | -$487.4B | 41.0% low |

**Verdict.** The hypothesis is refuted. Putting the premium distribution in the right place leaves the 2026-volume gap where it was and makes both earlier rows much worse. A consistent premium level is not what the row lacks, so nothing ships and the lane closes under its own rule.

**What the measurement shows.**

1. The earlier rows were close through an offset. With the family limit at the 31st and 36th percentile, the module taxed more premium dollars than a median cap reaches, and that excess covered a shortfall of 25% to 30% elsewhere. As CBO's medians rose faster than the module's premiums the offset ran out. The sequence 1.3%, 12.8%, 40.9% is the offset disappearing, not the model drifting.
2. With the limit at the median the module answers about **$487B for every edition**. CBO's figure rises from $651.4B to $825.7B. The module's level does not know which decade it is in: `JCT_TAX_EXPENDITURES["employer_health"]["annual_cost"]` ($250B) is applied in the policy's own first year, whether that year is 2026, 2028 or 2030, and grown from there.
3. The remaining shortfall at a consistent median has named candidates already on the record for the 2024 row: CBO also caps health-account contributions, which the premium distribution does not carry, and CBO lets compensation shift into taxable wages.

**For a later lane, with its own pre-registration (not opened here).** Date the expenditure level to the year its source states and grow it to each scored year, and anchor each tier's median on the limit CBO's text calls the median. The two belong together: the measurement above shows that either one alone moves the earlier rows in opposite directions. Both pre-registered tier rows would move, so the lane must register its predictions before a file is opened.
