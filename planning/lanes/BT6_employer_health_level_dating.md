# Lane BT6: date the employer-health expenditure level and anchor the medians (pre-registration)

Entered 2026-12-11, before any module file was opened for this lane. Owner go-ahead: "Go" (2026-12-11, thread "Improve model after CBO blind test"), on the follow-up named in the BT2 outturn.

Rules carried from the BT lanes: no constant fitted to any target; sourced mechanism; predictions entered before a module file is opened; a regression is reported as a regression; `cbo2027_opt41_employer_health_income_only` is already retired from the blind battery (BT2) and the archive is never recomputed.

## Mechanism (two parts, taken together)

BT2 measured that either part alone moves the earlier rows in opposite directions, so they are one lane.

1. **Date the level.** `JCT_TAX_EXPENDITURES["employer_health"]["annual_cost"]` ($250B) is applied in the policy's own first year, whichever year that is. The lane attaches the year the level's own source states (read from the citation when the file is opened; call it `Y0`) and grows it to each scored year on the scored vintage's own index. The index is CBO's nominal GDP path on that vintage, the same index the generic base uses since H2; no new growth constant.
2. **Anchor the medians.** CBO's text calls each limit the 50th percentile of premiums in the first cap year. Each tier's median in that year is set to that stated limit, for the edition the row names. The shape of the distribution around the median is untouched.

Not in scope: health-account contributions (FSA/HRA/HSA), which CBO also caps and the premium distribution does not carry; the compensation shift into taxable wages; the offset magnitude. All three stay named residuals.

## Predictions (arithmetic from the BT2 outturn, not a run)

With the medians anchored and the level still stamped at the first year, the module reads about $487B in every edition (BT2 step 2). Dating the level multiplies that by the index from `Y0` to the row's first year. `Y0` and the index are not known until the file is opened, so the prediction is the formula `487 x G(Y0 -> first year)`, and the table below evaluates it under the stated assumption `Y0 = 2024`, growth about 4% a year. If the source states a different year, the same formula is the registered prediction.

| Row | First year | Published | Today | Today's gap | Predicted | Predicted gap |
|---|--:|--:|--:|--:|--:|--:|
| 2022-volume income-only cap | 2026 | 651.4 | 659.9 | 1.3% high | about 527 | about 19% low |
| `cbo_opt56_employer_health_income_only` (2024 volume) | 2028 | 697.0 | 608.1 | 12.8% low | about 570 | about 18% low |
| 2026 volume (not blind) | 2030 | 825.7 | 488.3 | 40.9% low | about 617 | about 25% low |

Band: plus or minus 5 points on each, wider than BT5's because `Y0` is assumed.

**This is registered as a regression on both pre-registered rows.** The class "tax expenditure" (2 rows) would go from 7.1% to about 18.5%, through its CI ceiling of 9. What it buys is consistency: the three editions would read within about 7 points of each other where today they read 1.3% high, 12.8% low and 40.9% low, and the remaining shortfall of 18% to 25% is the same named omission (health accounts, compensation shift) in every edition, where today's two good rows are the offset BT2 measured.

## What ships, decided now

A gate may not be moved to go green and no constant may be tuned to close the gap. So the lane builds the dated level and the anchored medians as a **declared, non-default path** of the validation shape, with a script printing both readings for all three editions and tests pinning them. No tier row, preset or CI gate moves. Making it the default belongs with a lane that adds the health-account base from a published source; that is a separate registration and an owner decision.

## Falsification

- The three anchored-and-dated readings are not within 10 points of each other: the "one consistent shortfall" claim is refuted and the lane closes with that finding.
- Any shipped preset, tier row or gate moves while the path is non-default.
- `cold_holdout.py --json` must be byte-identical.

## Outturn

### 2026-12-11: measured as a controlled reading; registered figures landed; no module change

`scripts/bt6_employer_health_dated_level.py` prints the table and `tests/test_bt6_employer_health_dated_level.py` pins it. The reading is taken through patches in the script, so `tax_expenditures_core.py` is unchanged and nothing shipped can read the path.

**The level has no year.** The module's record for the $250B carries no source year, so step 1's "year the level's own source states" does not exist. The reading uses the registered assumption, 2024, which is the year of the premium distribution's own level (KFF 2024). The index is CBO's nominal GDP on each row's vintage (2024 to the first cap year: 1.083, 1.173, 1.292).

Ten-year deficit reduction, $B; shortfall is percent below the published figure (negative = above).

| Edition | Published | Today | Medians anchored only | Level dated only | Both | Registered |
|---|--:|--:|--:|--:|--:|--:|
| 2022 volume | 651.4 | 659.9 (-1.3%) | 486.0 (25.4%) | 714.4 (-9.7%) | 526.1 (**19.2%**) | about 19% |
| 2024 volume | 697.0 | 608.1 (12.8%) | 487.3 (30.1%) | 713.1 (-2.3%) | 571.4 (**18.0%**) | about 18% |
| 2026 volume (not blind) | 825.7 | 488.3 (40.9%) | 487.4 (41.0%) | 630.7 (23.6%) | 629.5 (**23.8%**) | about 25% |

1. All three land inside their bands, and the falsification condition did not fire: the three editions sit **5.8 points** apart (18.0% to 23.8% short) where today's readings are 42 points apart.
2. Either change alone splits the editions, as BT2 found: anchoring alone leaves all three 25% to 41% short; dating alone puts the two early rows above their targets.
3. It is the registered regression on both tier rows (1.3% to 19.2%, 12.8% to 18.0%), so it stays a diagnostic. The class "tax expenditure" would read about 18.6% against a ceiling of 9.

**What is left is one shortfall of about a fifth in every edition,** which is the size the named omissions would need to be: CBO also caps health-account contributions and lets compensation move into taxable wages, and the premium distribution carries neither.

**For a later lane (own registration, owner decision).** (a) Replace the undated $250B with a published, dated figure for the income-tax cost of the exclusion (JCT's tax-expenditure tables state one per fiscal year); (b) add the account-contribution base from a published source; then make the dated-and-anchored path the default with both in place. Not opened here.
