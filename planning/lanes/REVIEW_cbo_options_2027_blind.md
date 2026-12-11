# Lane CBO-2027: a blind test on CBO's next *Options* volume (pre-registration)

Entered 2026-12-07, before publication. Owner decision (2026-12-07, project
thread "Simplify how validation tiers are explained"): "Yes, set up the lane
now" on the question "Lock a CBO blind test before Thursday's Options release?"

CBO publishes *Options for Reducing the Deficit: 2027 to 2036* on Thursday
10 December 2026 at 2:00 PM Eastern (CBO press center, upcoming releases,
read 2026-12-07). **This file must be merged to `main` before that time.** Its
merge commit's timestamp is the evidence that the rules below were fixed
before anyone, including the author, could see a single figure in the volume.

## Why this lane exists

The sealed battery (`fiscal_model/validation/sealed.py`, lane REVIEW-2) holds
three scored rows, and all three are Tax Foundation's. Tax Foundation has its
own model, baseline and window, so a miss there mixes calculator error with a
difference between two models. The 44-row pre-registered tier is CBO, JCT and
Treasury, but the model has been fixed against its misses for a dozen waves.

A volume the model has never seen, from the official scorekeeper, published
after this lock, is the first chance to test the calculator **prospectively**
in the strict sense of `sealed.py` rule 6: nobody, the author included, has
seen these numbers.

## The rules (fixed now, before publication)

1. **Engine pin.** The test runs on `main` at commit
   `1b09693cb32d83e6b9e97238f6700e93fa3558db` (merge of PR #347,
   2026-12-07T12:17:39-05:00). This lane changes no engine code, so the
   engine at this file's merge commit is identical unless another PR touching
   `fiscal_model/` (outside `fiscal_model/validation/`) or `engine/` merges
   first. Scoring runs in a checkout of the pin. If `main`'s engine differs
   by the time rows are scored, both readings are reported, and **the pin's is
   the headline**.
2. **No model change aimed at these rows.** From this merge until every
   eligible row is scored, no change whose stated reason is anything in the
   2027 volume may merge. After scoring, `sealed.py` rule 3 applies: a miss is
   recorded, not fixed, and a row read for a fix leaves the battery.
3. **Selection is mechanical, by the existing bar.** Every option and every
   reported alternative in the volume is classified with the bar for
   `runnable` stated in `fiscal_model/validation/cbo_options.py` (the shape
   exists in `create_policy_from_score`; no parameter fitted to the target;
   every input stated by CBO), with the exclusion reasons already written in
   `scripts/extract_cbo_options_multi_volume.py` (`R_BASE`, `R_CREDIT`,
   `R_EXCISE`, `R_NEW_TAX`, `R_SS_BASE`, `R_SS_RATE`, `R_BUSINESS`, `R_FEE`,
   `R_ENFORCEMENT`, `R_SECA`, `R_UI`, `R_HEALTH_PAYROLL_ONLY`) and, for
   spending options, `is_level_budget_authority_path` at its current
   tolerance. **Every** option gets a verdict and a one-line reason, revenue
   and spending alike, so the battery's composition is auditable. No option is
   added or dropped by judgment. An option needing a new reason string is
   classified **not runnable** with that reason recorded.
4. **No new code to express a row.** If an option is runnable only after a
   code change, it is not in this test. It may enter a later lane.
5. **Window.** Each row is scored on fiscal years 2027-2036, with
   `scoring_window_first_year = 2027` and `scoring_vintage = cbo_feb_2026`,
   the way the Tax Foundation sealed rows are scored. The baseline CBO states
   for the volume is recorded per row and **not adjusted for**.
6. **Two commits.** Rows enter with `scoring_enabled=False` in one commit and
   are switched on in a later commit, as `sealed.py` rule 1 requires. Targets
   are transcribed with page or table references from CBO's own files.
7. **Repeat designs are reported apart.** Each row gets a design label by
   `fiscal_model.validation.current_evidence.reform_design`, using the
   repository's naming pattern (`cbo2027_opt<n>_<design>`). A row whose label
   is one of the 22 designs already in the pre-registered tier (listed below)
   is a **repeat design**: the number is new, but the model has learned from
   earlier editions of the same reform. Every other row is a **new design**.
   The two groups are summarised separately and never averaged together, and
   neither is ever pooled with the 44-row tier or with the Tax Foundation
   sealed rows.
8. **Report everything.** Every scored row is published, misses included, with
   a "Why the gap?" note drafted for any row 15% or more from its target
   (`COVERAGE_GAP_THRESHOLD_PCT`), for owner approval.

### The 22 designs already in the pre-registered tier

`agi_surtax_high_threshold`, `agi_surtax_low_threshold`, `all_rates`,
`biden_capital_gains_39`, `biden_high_income_tax`, `corporate_rate`,
`employer_health_income_only`, `fra_2023_discretionary_caps`,
`gains_at_death`, `hi_payroll`, `iija_2021_discretionary`,
`international_affairs`, `ltcg_qdiv`, `national_service`, `new_payroll`,
`nondefense_discretionary`, `pell_eligibility`,
`ssfa_wep_gpo_repeal_outlays`, `state_local_grants`, `top2_brackets`,
`top4_brackets`, `treasury_capgains_39_plus_stepup_elim`.

## Predictions (registered before publication)

- **Composition.** Most runnable rows will be repeat designs: the ordinary
  rate, capital-gains, corporate-rate, payroll-rate, AGI-surtax and
  employer-health options have appeared in every recent volume. New designs
  will be few, perhaps none.
- **Repeat designs.** Each repeat-design row lands inside its class's current
  outer band (the class's worst row in the pre-registered tier). The
  repeat-design mean lands at or under **15%**. If it lands above **20%**, the
  pre-registered tier's 10.5% overstates how the model does on a fresh
  edition of the same reforms, and the site must say so.
- **Corporate.** The corporate class sits at 8.7% only through a credit factor
  calibrated to Tax Foundation and PWBM. A fresh JCT corporate-rate row is the
  cleanest test of that transfer; no band is registered for it beyond the
  class's outer band.
- **New designs.** No point prediction. The unfitted reconstruction tier
  (37.7% over 39) is the reference for how unfamiliar shapes have done.
- **Tax cuts.** None. CBO's *Options* volumes list only deficit-reducing
  options, so this test cannot cover cuts. A tax-cut blind test needs its own
  protocol against JCT bill estimates published in 2027.

## What this lane does not claim

It is one volume. If the volume holds few runnable rows, the result is a
handful of cases and is reported as such, row by row, without a headline
average. Repeat designs test whether the model holds up on a new baseline and
law, not whether it can price a reform it has never met.

## Outturn (appended 2026-12-11)

**The lock held.** This file merged in `e833bb4` at 2026-12-07T12:42:45-05:00;
CBO published the volume (pub. 62259) on 2026-12-10 at 2:00 PM Eastern.
cbo.gov is blocked from the cloud and the owner's PC was offline, so the
targets were read from CBO's own option pages (`cbo.gov/budget-options/<id>`)
in a browser on 2026-12-11 and transcribed verbatim to
`fiscal_model/data_files/validation/cbo_options_2027/targets_transcribed.csv`.

**Classification.** All 64 options have a verdict and a one-line reason in
`cbo_options_2027/classification.csv`. 15 rows are runnable, across 11
options: 4 discretionary (32, 33, 34, 36; all four pass
`is_level_budget_authority_path`, the other ten discretionary options fail it)
and 11 revenue alternatives. All 22 mandatory options are out, as in 2024.
Three lines needed a reason string that did not exist and are therefore not
runnable (rule 3): option 44 (surtax on retirement account balances), option
63 (tariffs: `create_policy_from_score` has no tariff shape) and alternative
48.2 (payroll tax on all compensation: no benefits base).

**Composition.** 14 repeat designs and 1 new design
(`cbo2027_opt38_agi_surtax_300k_2pp`), as predicted.

**Commits.** Rows entered with scoring off in `312925f9`; scoring switched on
in `b8285570`. Scored in a checkout whose engine (`engine/` and `fiscal_model/`
outside `validation/`) is the pin `1b09693c` byte for byte, and again on the
branch: **both readings are identical to the cent**, because the only engine
change since the pin is `composer.py`.

### Repeat designs (14 rows), pin reading

| Row | CBO | Model | Gap | Class outer band |
|---|--:|--:|--:|--:|
| opt32 international affairs | -106.0 | -113.8 | -7.4% | 10.8 |
| opt33 national service | -10.4 | -10.6 | -1.6% | 10.8 |
| opt34 Pell eligibility | -23.3 | -21.1 | +9.3% | 10.8 |
| opt36 education/transport grants | -353.0 | -357.6 | -1.3% | 10.8 |
| opt37 all rates +2pp | -2,933.1 | -2,861.2 | +2.5% | 22.1 |
| opt37 top four brackets +2pp | -763.5 | -665.6 | +12.8% | 22.1 |
| opt37 top two brackets +2pp | -353.3 | -294.4 | +16.7% | 22.1 |
| opt38 AGI surtax 2pp > $20K/$40K | -3,157.7 | -2,121.1 | +32.8% | **8.5 (outside)** |
| opt38 AGI surtax 2pp > $100K/$200K | -1,191.2 | -839.4 | +29.5% | **8.5 (outside)** |
| opt41 employer health, income tax only | -825.7 | -488.3 | +40.9% | **12.8 (outside)** |
| opt45 LTCG/QDIV +2pp | -129.0 | -103.5 | +19.8% | 35.5 |
| opt47 accrued gains at death | -757.5 | -391.6 | +48.3% | **35.5 (outside)** |
| opt48 new 2% payroll tax | -2,732.6 | -2,963.3 | -8.4% | 34.6 |
| opt51 corporate 21% to 23% | -309.8 | -296.4 | +4.3% | 13.4 |

A positive gap means the model raises less than CBO. **Mean 16.8%, median
11.0%, 8/14 within 15%, 10/14 within 25%.** The prediction (mean at or under
15%) **missed**; the mean is under the 20% line that would oblige the site to
say the 44-row tier overstates performance. Four of 14 rows fall outside their
class's outer band; the prediction said none would.

### New designs (1 row)

| Row | CBO | Model | Gap |
|---|--:|--:|--:|
| opt38 AGI surtax 2pp > $300K/$600K | -455.4 | -405.9 | +10.9% |

One row; no average is reported.

### An entry error found after scoring (not corrected in the battery)

`AGI_BASE_RULE` (`validation/core.py`) puts a record on SOI's AGI column when
its source states the reform on AGI in as many words, and CBO's option 38 text
does ("a surtax of 2 percentage points on AGI above ..."). The rule is applied
through a by-id map, `_AGI_BASE_POLICY_IDS`, and the entry commit did not add
the three option-38 ids to it, so all three were scored on the taxable-income
column. That is an error of entry, not a model change, but it was found by
reading the gaps, so the blind reading above stays the headline (`sealed.py`
rule 3). With the rule applied the three rows read: $20K **-3,066.9 (+2.9%)**,
$100K **-1,101.0 (+7.6%)**, $300K **-505.6 (-11.0%)**, and the repeat-design
mean would be **13.1%** (median 8.0%, 10/14 within 15%, 12/14 within 25%), with
two rows outside their bands. Whether to carry the corrected rows as a
separately labelled second reading is the owner's call.

### "Why the gap?" drafts (rows 15% or more off; for owner approval)

The figures in each draft are measured; the stated causes marked "likely" are
hypotheses that have not been tested.

- **opt37 top two brackets, +16.7%.** The model raises less than CBO at the top
  of the schedule; its 2018 sibling also misses, by 17.6%. Likely cause:
  the top-tail base is SOI's TY2023 panel grown on CBO's nominal index, which
  may carry less income above $525,600 than JCT's microdata does.
- **opt38 AGI surtaxes, +32.8% and +29.5%.** Scored on the taxable-income
  column through the entry error above; on the AGI column CBO's own text names
  they read +2.9% and +7.6%.
- **opt41 employer health, +40.9%.** CBO's estimate rose 18% from the 2024
  edition ($697B to $826B) while the model's fell, because CBO's caps are
  higher ($12,000/$29,100 in 2030 against $10,000/$24,400 in 2028) and, likely,
  the module's premium distribution leaves less above the higher cap than
  CBO's premium projection does. The 2024 design
  priced on this window and vintage reads -$707.7B, so the gap is the cap
  level against the premium path, not the window.
- **opt45 LTCG/QDIV, +19.8%.** CBO raised its estimate 25% from the 2024
  edition ($103.3B to $129.0B); the model rose 12%. Likely cause: the
  realizations base grows more slowly on the February 2026 baseline than
  CBO's does.
- **opt47 gains at death, +48.3%.** Already the class's worst row in 2024
  (35.5% under). CBO raised its estimate 41% ($536.1B to $757.5B); the model
  rose 13%. Likely cause: the gains-at-death level, the half of lane H5's
  correction that was never made: the flow that sets the level implies a death exit about seven
  times smaller than the one the stock is priced on.

No model change follows from any of these (rule 2 and `sealed.py` rule 3).


## Addendum (2026-12-11, after the owner's review)

- **Both surtax readings are published** (owner decision): 16.8% stays the headline, and the corrected-entry reading (13.1% for the 14 repeat designs) is shown beside it. The third surtax, a new design, goes from 10.9% low to 11.0% high; it is shown too.
- **The original result is archived** in `cbo_options_2027/blind_result_2026-12-11.json` with the lock, entry and scoring commits and the engine pin. `scripts/cbo2027_blind_test.py` prints the archive by default and recomputes nothing; `--current` prints a separate reading under the current model revision, labelled not the blind test.
- **One retirement rule.** A row leaves the blind battery on the day its gap is studied to diagnose a miss or choose a fix, whether or not a code change follows. The three option-38 rows retired on 2026-12-11 under it. Retired rows keep their place in the original 14-row and 1-row results.
- **Entry checks** (`validation/entry_checks.py`): a new generic income-tax row must state its income column on the row, "agi" needs the source's sentence, and a spending row must state its account class. A legacy lookup does not satisfy the check, and text that says "adjusted gross income" against a taxable-income declaration fails.
- **Precision.** The archived figures keep the convention they were computed under (row gaps rounded to one decimal before means and band counts). Later readings use full precision and round only for display.
- **Next release.** CBO links a workbook of budgetary effects on the release page. Compare hand-entered targets with it by option, alternative, fiscal window and measure (a match to a revenue line where the target is the deficit change must fail even if the figures round alike), and compare annual series where timing matters. Not done for this volume: the targets were read from the option pages because cbo.gov's files could not be fetched from the cloud; the owner's review checked all 15 ten-year amounts against the 11 option pages.
- **Composition caveats for anyone quoting the mean.** It weights each repeat row's absolute percentage error equally; it is not dollar-weighted and not an estimate for the whole calculator. Several rows are alternatives within one option; 11 of 64 options supplied a runnable row, all revenue or discretionary. The corporate row read the February 2024 receipts path, and the four spending rows share one spend-out class.
