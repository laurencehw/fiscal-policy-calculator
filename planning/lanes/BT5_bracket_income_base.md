# Lane BT5: price statutory-bracket rate changes on CBO's bracket income (pre-registration)

Entered 2026-12-11, before any module file was opened for this lane. Owner go-ahead: "Go" (2026-12-11, thread "Improve model after CBO blind test"), on the two follow-up lanes named in the BT2 and BT3 outturns.

Rules carried from the BT lanes: no constant is fitted to any target; the mechanism must be sourced; predictions are entered here before a module file is opened; a regression is reported as a regression; the 2027 blind archive (`cbo_options_2027/blind_result_2026-12-11.json`) is never recomputed, and the three option-37 rows are already retired from the blind battery (BT3), so any 2027 reading from this lane is labelled not blind.

## Mechanism

A change of `r` points on a set of statutory ordinary brackets raises, before any response, `r` times the ordinary taxable income in those brackets. CBO publishes that income by bracket and calendar year in *Revenue Projections, by Category* (`rev_iit_bracket_1..7`, transcribed in `cbo_income_detail.csv`). The lane reads the static base of a statutory-bracket rate change from that series, on the edition the row's own source names, in place of the SOI base grown on the nominal-income index.

Scope, fixed now:

1. **Only rows whose source states the reform as a set of statutory brackets** (the CBO *Options* "raise rates on the top N brackets / all brackets" rows, `threshold_indexation="statutory"` or all-bracket). Dollar-threshold rows (`biden_high_income_tax`, the surtaxes, Tailor's typed thresholds) are untouched.
2. **Only where the edition's series covers all ten years of the row's window.** A row whose window is partly outside the series keeps today's base and today's number to the cent. On `scripts/ordinary_base_decomposition.py`'s own coverage column that leaves the three 2018-volume rows (8 of 10 years) unchanged.
3. **The response is not touched.** The behavioural weight (`behavioral_weight.py`, lane SSG) and the ETI stay as they are, applied to the new static figure in the same proportion as today.
4. Fiscal-year phasing of calendar-year income follows whatever the generic path does today; no new timing constant.

## Predictions (arithmetic, not a run)

From the table `scripts/ordinary_base_decomposition.py` prints on this commit: predicted total = CBO static times the calculator's current total-to-static ratio for that row. Ten-year deficit reduction, $B.

| Row | Published | Today | Today's gap | Predicted | Predicted gap |
|---|--:|--:|--:|--:|--:|
| `cbo2019_opt1_all_rates_1pp` | 905.4 | 971.7 | 7.3% high | unchanged | 7.3% high |
| `cbo2019_opt1_top2_brackets_1pp` | 123.4 | 101.6 | 17.7% low | unchanged | 17.7% low |
| `cbo2019_opt1_top4_brackets_1pp` | 222.9 | 216.5 | 2.9% low | unchanged | 2.9% low |
| `cbo2021_opt1_all_rates_1pp` | 884.0 | 1,044.9 | 18.2% high | 1,078.7 | 22.0% high |
| `cbo2021_opt1_top2_brackets_1pp` | 113.8 | 107.9 | 5.2% low | 125.4 | 10.2% high |
| `cbo2021_opt1_top4_brackets_1pp` | 203.3 | 232.6 | 14.4% high | 252.4 | 24.1% high |
| `cbo2023_opt13_top4_brackets_2pp` | 501.9 | 494.3 | 1.5% low | 547.7 | 9.1% high |
| `illustrative_1pp_all` | 1,081.3 | 1,320.5 | 22.1% high | 1,339.3 | 23.9% high |
| `cbo_opt45_all_rates_1pp` | 1,185.3 | 1,182.1 | 0.3% low | 1,236.6 | 4.3% high |
| `cbo_opt45_top4_brackets_2pp` | 569.5 | 521.0 | 8.5% low | 588.1 | 3.3% high |
| `biden_high_income_tax` | 245.9 | 242.7 | 1.3% low | unchanged | 1.3% low |

Band on each moved row: predicted gap plus or minus 3 points (the arithmetic ignores fiscal-year phasing and the filing-status split).

**This is registered as a net regression on the pre-registered tier.** One row of seven improves (`cbo_opt45_top4_brackets_2pp`). The class "ordinary rate change" goes from 9.0% to about **11.4%** (error mass 99.2 to about 126), against a CI ceiling of 12; the pooled 44-row mean goes from 10.5% to about **11.1%**; `cbo2021_opt1_top4_brackets_1pp` lands near the 25% line, so the within-25 count may fall by one.

Why a sourced base makes rows worse: the base and the response were partly cancelling. The published totals imply a larger response than the calculator applies (the last column of the same script: 0.12 to 0.41 of static, against the calculator's 0.09 to 0.26 on the same rows). With the base corrected upward, the short response is what is left, and the rows cross to "high".

Not-blind 2027 readings (arithmetic from the BT3 outturn): top two near 19% high (was 16.7% low), top four near 1% low (was 12.8% low), all rates near 0.5% low (was 2.5% low).

## What ships, decided now

Because the registered outturn is a regression whose cause is the response and not the base, the lane builds the bracket-income base as a **declared, non-default static path** with a test and a script that prints both readings. No tier row, preset, Tailor number or CI gate moves in this lane. Making it the default is a separate owner decision, to be taken with a sourced response at the top, because the two belong together (the precedent is SOI cell calibration: opt-in until the SALT mechanism was fixed under it). The owner may instead choose to make it the default here and take the regression; the pre-registered figures above are the ones that outturn would be held to.

## Falsification

- Any row outside scope moves by a cent.
- A 2018-volume row moves.
- A moved row lands outside its band: reported as a missed prediction, not adjusted.
- `cold_holdout.py --json`, the dashboard and the donor matrix must be byte-identical while the path is non-default.

## Outturn

### 2026-12-11: built as a non-default path; every registered figure landed

`TaxPolicy.static_base_source` (`"soi"` by default, `"cbo_bracket_income"` opt-in) and one branch in `scoring_engine._score_tax_policy`. `scripts/bt5_bracket_income_base.py` prints the table and `tests/test_bt5_bracket_income_base.py` pins it. Nothing shipped sets the field (a test greps for it), so no tier row, preset, Tailor number or gate moved; `cold_holdout.py --json` is byte-identical.

Ten-year deficit reduction, $B; gap is signed, positive = calculator above the published figure.

| Row | Published | Today | Gap | On bracket income | Gap | Registered |
|---|--:|--:|--:|--:|--:|--:|
| `biden_high_income_tax` | 245.9 | 242.7 | -1.3% | kept on SOI base | -1.3% | unchanged |
| `cbo2019_opt1_all_rates_1pp` | 905.4 | 971.7 | +7.3% | kept on SOI base | +7.3% | unchanged |
| `cbo2019_opt1_top2_brackets_1pp` | 123.4 | 101.6 | -17.6% | kept on SOI base | -17.6% | unchanged |
| `cbo2019_opt1_top4_brackets_1pp` | 222.9 | 216.5 | -2.9% | kept on SOI base | -2.9% | unchanged |
| `cbo2021_opt1_all_rates_1pp` | 884.0 | 1,044.9 | +18.2% | 1,078.7 | +22.0% | +22.0% |
| `cbo2021_opt1_top2_brackets_1pp` | 113.8 | 107.9 | -5.1% | 125.5 | +10.3% | +10.2% |
| `cbo2021_opt1_top4_brackets_1pp` | 203.3 | 232.6 | +14.4% | 252.4 | +24.2% | +24.1% |
| `cbo2023_opt13_top4_brackets_2pp` | 501.9 | 494.3 | -1.5% | 547.7 | +9.1% | +9.1% |
| `cbo_opt45_all_rates_1pp` | 1,185.3 | 1,182.1 | -0.3% | 1,236.7 | +4.3% | +4.3% |
| `cbo_opt45_top4_brackets_2pp` | 569.5 | 521.0 | -8.5% | 588.1 | +3.3% | +3.3% |
| `illustrative_1pp_all` | 1,081.3 | 1,320.5 | +22.1% | 1,339.2 | +23.9% | +23.9% |

Class mean absolute gap: **9.0% today, 11.5% on bracket income** (registered: about 11.4%). Worst miss against a registered gap: 0.1 point. One row of seven gets closer.

2027 volume, option 37, **not blind** (retired by BT3): top two +18.7% (was -16.7%; registered near 19% high), top four -1.3% (was -12.8%; registered near 1% low), all rates -0.5% (was -2.5%; registered near 0.5% low).

**Reading.** The base is CBO's own and every moved row sits at or above its published figure once it is used, by 3% to 24%. That is the response: the calculator's offset is too small on these designs, most of all on the 2020-volume rows and at the top. The opt-in path stays off until a sourced response is registered with it.

**One caveat the registration did not state.** The three 2020-volume rows and `illustrative_1pp_all` are priced on the bracket series of the edition their vintage reads, which is a later edition than the one the option was scored on and so contains years that were outturns, not projections. Their "high" readings are partly a baseline that turned out larger than JCT's at the time. The two 2024-volume rows and the 2027 rows do not have that problem.

## Note added 2026-12-22

The IRS base this lane compares against has since been corrected at thresholds that fall inside an income class ([`REVIEW_income_class_split.md`](REVIEW_income_class_split.md)). On the corrected base the ordinary-rate class averages 12.6%, against 15.1% on CBO's bracket income. Without Treasury's row, which that lane also re-priced, the two are 10.0% and 12.8%. CBO's bracket income therefore stays opt-in, for the reason given above: what is left is the size of the response.
