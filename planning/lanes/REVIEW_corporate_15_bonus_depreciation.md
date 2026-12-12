# Lane REVIEW-CORP15: the 15% corporate preset's bundled depreciation leg

Outside review of 12 December 2026, backlog task 03. Opened 2026-12-12.
This file is the reconciliation and the pre-registration. Nothing in this
commit changes a score; the build commit, if the owner takes option A below,
follows it and appends an outturn.

## 1. The question

The Trump Corporate 15% preset (`corporate-15pct`) scores **+$1,230.2B** on
FY2026-2035. Tailor's rate-only run of the same rate cut scores **+$941.7B**.
The review asked what the **$288.5B** between them is, and warned against
reading it as a pure depreciation cost.

## 2. Reconciliation (`scripts/corporate_bonus_reconciliation.py`)

Two runs of the preset's own factory (`create_republican_corporate_cut`,
`CORPORATE_APP_MODE = derived`, start FY2026, the scorer the site export
uses), identical except for `extend_bonus_depreciation`. Deficit convention,
$B.

| FY | bundled | rate-only | difference |
|---|--:|--:|--:|
| 2026 | +87.5 | +69.0 | +18.5 |
| 2027 | +116.8 | +91.0 | +25.7 |
| 2028 | +118.2 | +91.6 | +26.6 |
| 2029 | +120.9 | +93.4 | +27.6 |
| 2030 | +123.9 | +95.2 | +28.7 |
| 2031 | +126.7 | +96.8 | +29.9 |
| 2032 | +128.4 | +97.3 | +31.2 |
| 2033 | +131.5 | +99.3 | +32.2 |
| 2034 | +135.8 | +102.4 | +33.5 |
| 2035 | +140.5 | +105.7 | +34.8 |
| **10-yr** | **+1,230.2** | **+941.7** | **+288.5** |

Static revenue effect: bundled -1,398.0, rate-only -1,070.1. Behavioral
offset: bundled -167.8, rate-only -128.4. The rate-only run reproduces
Tailor's `rate=-6` corporate run to the cent.

What the $288.5B is:

- `CorporateTaxPolicy._estimate_bonus_depreciation_effect` returns a fixed
  **-$28.0B a year** of revenue whenever `extend_bonus_depreciation` is set.
  The code comment ("~$25-30B/year ... current law raises revenue as bonus %
  drops") has **no source**, and describes the TCJA phase-down (80% in 2023
  falling to 0% in 2027), which is no longer the law.
- That flat amount then passes through the derived path's §6655 payment
  convolution and the behavioral offset, which is why the yearly difference
  runs 18.5 to 34.8 rather than 28.0 flat. So the $288.5B is "unsourced
  constant, then the model's own timing and response", not a depreciation
  estimate.
- **Current law already contains permanent 100% expensing.** P.L. 119-21
  restored 100% bonus depreciation permanently for property acquired after
  19 January 2025. JCT scores it in JCX-35-25, chapter 3, item A.1, "Full
  expensing for certain business property", at **-$362,650M** of revenue
  over FY2025-2034 (`pl119_21_full_expensing` in
  `fiscal_model/data_files/validation/pl119_21_jct_line_items.csv`). Against
  the current-law baseline every other preset is scored on, "extend bonus
  depreciation" therefore adds **nothing**: it is the AMT-extension problem
  of task 01 in a second costume, inside a live preset rather than an
  archived one.

What the published figures cover: the rate cut alone. PWBM **+$595.0B** and
Tax Foundation **+$673.1B**, both conventional, both FY2025-2034
(`target_revisions.trump_corporate_15.v2`). The catalog's **$673.0B** list
price is the Tax Foundation figure rounded in `fiscal_model/app_data.py`; the
two names refer to one number. The separate **$595B** is PWBM's, the range's
low bound. Neither includes depreciation.

## 3. Options put to the owner

- **A (recommended). Rate-only on current law.** The preset scores the rate
  cut alone, because the depreciation leg is already law. The bundled figure
  stays in this file and in the frozen snapshots as the pre-2025-law campaign
  bundle.
- B. Keep the bundle and flag the preset "under review".
- C. Split: a current-law rate-only preset plus an archived campaign-bundle
  row with a `pre_2025_law` status, like the AMT and TCJA rows.

## 4. Pre-registration for option A

Mechanism: `create_republican_corporate_cut` stops setting
`extend_bonus_depreciation=True`; the constant itself is not retuned or
deleted (it remains reachable for an explicit pre-2025-law question).

Predictions, each checked by running the code, not by arithmetic:

| Quantity | Before | Predicted after |
|---|--:|--:|
| Preset `corporate-15pct`, FY2026-2035 conventional | +$1,230.2B | **+$941.7B** |
| Scorecard row `trump_corporate_15` (FY2025-2034, against +$673.1B) | +$1,217.4B, 80.9% | **+$928.6B, 38.0%** |
| Out-of-sample 44 rows, sealed batteries, CBO 2027 blind record | | **byte-identical** (no corporate pre-registered row sets the flag) |
| Every other preset, static and dynamic | | **byte-identical** |

Falsification: if any row other than the two above moves, or either lands
more than $0.5B from its prediction, the build stops and this file records
why.

Owed with the build: a Decision 6 caption on the preset stating the
baseline change (not only the number), the preset description no longer
saying "with bonus depreciation extended", regenerated `site_data` and
`current_evidence.json`, and the unfitted-reconstruction tier reported both
ways, because the move is a scope correction, not an accuracy gain. The
December blind record (16.8% headline) is untouched by construction.

## 5. Outturn (2026-12-12, owner chose option A)

Laurence chose "Rate-only on current law" on 12 Dec 2026. Built as
pre-registered: `create_republican_corporate_cut` no longer sets
`extend_bonus_depreciation`; `_estimate_bonus_depreciation_effect` and its
-$28B constant are untouched and still reachable.

| Quantity | Predicted | Measured |
|---|--:|--:|
| Preset `corporate-15pct`, FY2026-2035 conventional | +$941.7B | **+$941.7B** (941.71) |
| Preset dynamic total (FRB/US-Lite view) | not registered | +$924.4B (was +$1,251.3B) |
| Scorecard `trump_corporate_15`, against +$673.1B | +$928.6B, 38.0% | **+$928.6B, 38.0%** |
| Out-of-sample 44 rows (`cold_holdout.py --json` Tier 1) | byte-identical | **identical**; only the reconstruction-tier summary and this row moved |
| CBO 2027 blind record (`cbo2027_blind_test.py`) | byte-identical | **byte-identical** |
| Every other preset | byte-identical | identical (five SALT/states files differed only in the last float digit on regeneration and were left as committed) |

Every figure landed within $0.5B, so the falsification condition did not
fire.

Things that moved because this row moved, reported both ways as section 4
asked:
- Unfitted reconstruction tier, 39 rows: **37.7% -> 36.6%**. Held-in-place
  reading with the two retired rows: **55.2% -> 54.2%**. Same 39 rows either
  side, so this is the one row's movement. It is a scope correction (the
  scenario now prices the reform the two documents price), not an accuracy
  gain, and should be read that way.
- Decision 1's corporate metric (mean over the three published corporate
  targets): `reported` **62.75% -> 48.18%**, `derived` **40.43% -> 26.13%**.
  `derived` still wins, so the app default is unchanged. The `reported`
  regression pin for the cut moved 1,491.76 -> 1,197.61 (the rate leg the
  old scope note already quoted).
- The scorecard row's `scope_differs` verdict and the approved miss note's
  scope_mismatch cause were removed, because the scope now matches. The
  approved note keeps its base_definition_gap cause (the cut/increase
  asymmetry). That edits owner-approved public copy and is called out in the
  PR.

Decision 6: the explanation ships as erratum ERR-2026-005 (/changes and the
errata record), a `changes.json` preset entry (+$1,230.2B -> +$941.7B), and
the preset's description and public limitation now saying the preset is the
rate cut alone because full expensing is already permanent under P.L. 119-21.
