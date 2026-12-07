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

## Outturn

To be appended after publication: the volume's option list with verdicts, the
entry commit, the scoring commit, and each row's target, model figure and gap,
in the two groups above.
