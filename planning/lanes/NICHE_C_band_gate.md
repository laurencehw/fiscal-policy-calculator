# Lane NICHE-C: when a class error band may be shown

*Pre-registered 2026-12-06 against `main` @ `9d6e5c1` plus the tier-badge
branch (`59d4c4e`), before any code change. Outturn appended at the end of the
lane, in the last commit.*

Scope: niche plan Revision 1, decision 4, and spec A4. No model output, target,
manifest, threshold or scorecard row changes. The lane changes only **which
figures carry a class error band** and what a figure says when it carries none.

## 1. The rule being registered

A scored figure shows a class error band only when all of these hold.

1. The policy classifies into a class of the pre-registered tier
   (`classify_policy_object`). Unchanged.
2. For a plain rate change, a row of the same class tests a rate change of the
   same direction, and the change is no larger than the largest such row. The
   ceiling stays at 1.0 times the largest tested step. Unchanged
   (`outside_tested_range_reason`).
3. **New.** The class holds at least **three distinct reform designs**
   (`current_evidence.reform_design`) whose published score has the **same
   fiscal sign** as the figure being scored (deficit-reducing or
   deficit-increasing, read from the sign of the ten-year total).

Sealed rows are never counted toward rule 3 and never enter a band. When a band
is withheld the response carries a reason code and all four range fields
(`uncertainty_low`, `uncertainty_high`, `outer_low`, `outer_high`) are null.

Reason codes: `no_class_rows`, `untested_sign`, `step_size_out_of_range`,
`too_few_designs`.

Why three designs and not three rows: CBO prices the same option in several
*Options* editions and at one and two points, and those rows miss by about the
same share. Eight payroll rows are two designs. A range drawn from two designs
describes those two designs.

The band's own statistics (mean, median, worst row, rows inside the mean) are
not changed by this lane. They stay row-weighted over the class. Every class
that passes rule 3 today has rows of one sign only, so no band mixes signs; a
test will fail if a mixed-sign class ever becomes eligible, so that the
statistics get revisited then.

## 2. Starting numbers

Measured on the branch point from `tier1_class_bands()`, `reform_design` and the
scorecard's `official_10yr_billions`.

| Class | Rows | Distinct designs, deficit-reducing | Distinct designs, deficit-increasing | Band today |
|---|---|---|---|---|
| ordinary rate change | 11 | 4 | 0 | yes |
| capital gains | 7 | 4 | 0 | yes |
| discretionary spending | 5 | 5 | 0 | yes |
| AGI-inclusive surtax | 4 | 2 | 0 | yes |
| payroll | 8 | 2 | 0 | yes |
| corporate | 4 | 1 | 0 | yes |
| tax expenditure | 2 | 1 | 0 | yes |
| enacted-law spending | 3 | 1 | 2 | yes |

Eleven of the 54 exported presets carry a class band today.

## 3. Predictions

### 3.1 Classes

Three classes keep a band for deficit-reducing reforms: ordinary rate change,
capital gains, discretionary spending. Five lose it for every reform
(`too_few_designs`): AGI-inclusive surtax, payroll, corporate, tax expenditure,
enacted-law spending. No class has a band for a deficit-increasing reform.

### 3.2 Presets

| Preset | Class | Band before | Band after | Reason code after |
|---|---|---|---|---|
| `top-rate-39-6` | ordinary rate change | yes | **yes** | |
| `medicare-surcharge-2pp` | AGI-inclusive surtax | yes | no | `too_few_designs` |
| `niit-expand` | payroll | yes | no | `too_few_designs` |
| `ss-cap-90pct` | payroll | yes | no | `too_few_designs` |
| `ss-cap-eliminate` | payroll | yes | no | `too_few_designs` |
| `ss-donut-250k` | payroll | yes | no | `too_few_designs` |
| `cap-employer-health-exclusion` | tax expenditure | yes | no | `too_few_designs` |
| `charitable-deduction-cap` | tax expenditure | yes | no | `too_few_designs` |
| `salt-cap-40k-permanent` | tax expenditure | yes | no | `too_few_designs` or `untested_sign` |
| `salt-cap-repeal` | tax expenditure | yes | no | `too_few_designs` or `untested_sign` |
| `step-up-basis-eliminate` | tax expenditure | yes | no | `too_few_designs` |

The two SALT presets raise the deficit, and the tax-expenditure class has no
deficit-increasing row, so their code depends on which check runs first. I
register the order: sign before count, so both read `untested_sign`.

So **ten of the eleven presets lose their band and one keeps it.** The other 43
presets carry no band before or after. No preset gains a band. Every preset's
conventional and dynamic totals are unchanged to the cent.

### 3.3 Tailor

Custom runs keep a band only for an ordinary rate increase of up to 2.6 points
and a capital gains increase of up to 19.6 points. Payroll, corporate and
surtax runs lose theirs. Cuts were already withheld and stay withheld.

### 3.4 What does not move

The 44 pre-registered rows, their 10.5% mean, the by-class table, the sealed
checks, both calibrated tiers, leave-one-out, and every scorecard entry.

## 4. What the reader sees instead

A figure whose class is below three designs says so in one sentence and links
to the class's rows on `/audit#by-class`, where each row's gap is listed. The
home page keeps offering such presets beside `top-rate-39-6`, with the
sentence in place of the range.

## 5. Outturn

Measured on a full local `scripts/export_static.py` run with the gate in place
(fingerprint `7698ffc499f7`), compared file by file with the committed export.

**Every prediction in section 3 held.**

- Classes: ordinary rate change, capital gains and discretionary spending keep
  a band for deficit-reducing reforms; the other five show none; no class has
  one for a deficit-increasing reform.
- Presets: `top-rate-39-6` keeps its band with the same four range figures as
  before. The ten others in the table lose theirs, all four range fields null.
  Eight read `too_few_designs` and the two SALT presets read `untested_sign`,
  as registered. No preset gained a band.
- Totals: no conventional or dynamic ten-year total moved. One preset
  (`tcja-full-extension`) differs in the sixteenth significant figure between
  two local runs, which is floating-point noise below the snapshot's
  six-figure fingerprint.
- Reason codes across all presets: 35 `no_class_rows`, 8 `too_few_designs`,
  5 `untested_sign`, 4 `step_size_out_of_range`, 1 with a band.

**One error in the registration.** Section 2 says 54 exported presets. There
are 53; I counted `presets/index.json` as a preset. So "the other 43" in
section 3.2 is 42. No prediction depends on the count.

**What the PR commits.** Only `site_data/schema/score-result.v1.json` (the six
new optional credibility fields), because a test compares it with the API
model. The presets, evidence and snapshot are left for the nightly export, so
the live pages keep the old bands until it runs. The web code and tests pass
on both the committed export and the fresh one.

**Not done here.** The band statistics are still row-weighted over the whole
class. `tests/test_band_gate.py` fails if a class ever becomes eligible while
holding rows of both signs, which is when that must be revisited.
