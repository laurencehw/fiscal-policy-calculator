# Baseline rollover

## What a rollover is

A baseline rollover moves the calculator from one Congressional Budget Office (CBO) Budget and Economic Outlook vintage to the next, and usually shifts the ten-year budget window forward with it. Today the app and website serve one active baseline, so switching the default moves preset scores, custom scores, charts, and baseline deficit paths onto the new vintage and window. Figures a reader has already cited, frozen classroom assignment links, old immutable snapshots, and historical benchmark rows scored on earlier windows must not silently move or rewrite their past answers.

## Where the baseline lives today

Every row below records what depends on the CBO baseline today, where it lives in the repository, whether it is keyed by vintage today, and what changes at a rollover. A table read from a single file with no vintage in its path or columns is marked `no`.

| What | File and symbol | Keyed by vintage today? | What changes at rollover |
|---|---|---|---|
| Vintage enum and default | `fiscal_model/baseline.py` (`BaselineVintage` L21-25, `CBOBaseline.__init__` L647-663 with the default at L660-661, `CBOBaseline.baseline_vintage_date` L690-697, `VINTAGE_SOURCE_DOCUMENT` L291-304) | yes (enum members `cbo_feb_2024`, `cbo_jan_2025`, `cbo_feb_2026`) | Add new enum member, human label, citation string, and switch the default in `CBOBaseline.__init__`. |
| Hand-entered assumptions and fallback levels | `fiscal_model/baseline.py` (`_ASSUMPTION_FIRST_YEAR` L335-339, `_HAND_ENTERED_ASSUMPTIONS` L341-345, `vintage_assumptions` L348-380, `EconomicAssumptions` L389-419, `CBOBaseline._use_hardcoded_fallback` L887-936, `VINTAGE_SOURCING` L211-213) | partly (maps keyed by enum, while `EconomicAssumptions` defaults and `_use_hardcoded_fallback` `else` branch hard-code February 2026) | Add new vintage to `_ASSUMPTION_FIRST_YEAR` and `_HAND_ENTERED_ASSUMPTIONS` (or `vintage_assumptions` raises `ValueError` at L370-371), and update fallback defaults. `VINTAGE_SOURCING` updates automatically from `cbo_baseline_data`. |
| Budget and economic baseline tables and provenance | `fiscal_model/cbo_baseline_data.py` (`BUDGET_PATH`, `ECONOMIC_PATH`, `PROVENANCE_PATH`, L34-37), `fiscal_model/data_files/cbo_baseline/` (`cbo_budget_baseline.csv`, `cbo_economic_baseline.csv`, `PROVENANCE.csv`, `sources/`), `scripts/fetch_cbo_baseline.py` (`REPOS`, `VINTAGES`, `DIGESTS`, L115-199) | yes (`vintage` column in both CSVs and `PROVENANCE.csv`) | Pin new commit and SHA-256 digests in `scripts/fetch_cbo_baseline.py`, add new vintage to `VINTAGES`, run fetcher with `--save-sources`, and review `cross_check_bfm` (L643). |
| Statutory tax parameters and provenance | `fiscal_model/cbo_tax_parameters.py` (`PARAMETERS_PATH`, `PROVENANCE_PATH` L37-39, `DEFAULT_BASELINE_VINTAGE` L66), `fiscal_model/data_files/cbo_tax_parameters/` (`cbo_tax_parameters.csv`, `PROVENANCE.csv`), `scripts/fetch_cbo_tax_parameters.py` (`REPO_COMMIT`, `VINTAGES`, `DIGESTS`, `PERMANENT_RATES`, L93-168) | partly (`vintage` column in CSV, while `DEFAULT_BASELINE_VINTAGE` is a separate hard-coded string and `behavioral_weight._schedule_vintage` at `fiscal_model/behavioral_weight.py:41-49` picks the first vintage containing `soi_year` instead of the scored baseline) | Pin new source commit and digest in `scripts/fetch_cbo_tax_parameters.py`, add vintage to `VINTAGES` and `PERMANENT_RATES` if applicable, regenerate CSV and `PROVENANCE.csv`, and update `DEFAULT_BASELINE_VINTAGE`. Callers in `policies_core.py` (L370, L798), `payroll.py` (L368-390, L512), and `supply_channel.py` (L65-74) read the keyed table. |
| Income detail tables and provenance | `fiscal_model/cbo_income_detail.py` (`DETAIL_PATH`, `PROVENANCE_PATH`, L28-30), `fiscal_model/data_files/cbo_income_detail/` (`cbo_income_detail.csv`, `PROVENANCE.csv`, `sources/`), `scripts/fetch_cbo_income_detail.py` (`REPO_COMMIT`, `VINTAGES`, `DIGESTS`, L78-120), callers `BaselineProjection.income_base_index` (`baseline.py:583-616`) and `cbo_income_ratio` and `income_base_ratio` (`scoring_engine.py:60-111`) | yes (`vintage` column in CSV and `PROVENANCE.csv`) | Pin new commit and SHA-256 digest in `scripts/fetch_cbo_income_detail.py`, add vintage to `VINTAGES`, and run `python scripts/fetch_cbo_income_detail.py` to append rows and write `sources/`. |
| Corporate base levels in baseline module | `fiscal_model/baseline.py` (`_VINTAGE_CORPORATE_BASE_LEVELS` L231-242, `CORPORATE_RECEIPTS_SOURCING` L275-288, `CBOBaseline._load_from_data_sources` L831, `CBOBaseline._apply_published_budget` L1039) | yes (dict keyed by `BaselineVintage`) | Add new vintage entry to `_VINTAGE_CORPORATE_BASE_LEVELS` (L831 indexes it directly and raises `KeyError` without one). For transcribed vintages, `_apply_published_budget` replaces corporate receipts from the budget CSV. |
| Corporate receipts path in corporate module | `fiscal_model/corporate.py` (`CBO_RECEIPTS_PATH` L175-177, `CORPORATE_APP_MODE` L152, `CORPORATE_RECEIPTS_VINTAGE` L211, `CORPORATE_RECEIPTS_BLOCK_SOURCING` L227-232, `CORPORATE_RECEIPTS_BLOCK_DOCUMENT` L238-255), `fiscal_model/data_files/corporate/cbo_corporate_receipts.csv` | yes (`vintage` column in CSV, currently `cbo_apr_2018`, `cbo_sep_2020`, `cbo_may_2022`, `cbo_feb_2024` only) | Decide whether to append a new receipts block and switch `CORPORATE_RECEIPTS_VINTAGE` (currently `cbo_feb_2024`, not `cbo_feb_2026`). Moving `CORPORATE_RECEIPTS_VINTAGE` changes corporate preset scores and requires a pre-registered lane. |
| Budget window | `fiscal_model/baseline.py` (`APP_DEFAULT_START_YEAR` L46, `CBOBaseline.__init__` L647, `BaselineProjection.start_year` L428), `fiscal_model/scoring_engine.py` (`FiscalPolicyScorer.__init__` L122), `fiscal_model/policies_core.py` (`Policy.start_year` L233), `fiscal_model/validation/core.py` (`DEFAULT_VALIDATION_START_YEAR` L198) | no (single integer constants, not keyed by vintage) | Update `APP_DEFAULT_START_YEAR` (currently `2026`) and `CBOBaseline.__init__` `start_year` (`2026`) if the app window rolls forward. Keep library and validation defaults at `2025` unless a pre-registered lane changes validation windows. |
| Law status assumed by baseline | `fiscal_model/policy_status.py` (`STATUS_AS_OF` L30, `PolicyStatus.pre_2025_law` L57, `POLICY_STATUS_MAP` L78-195), `fiscal_model/current_law_view.py` (`CURRENT_LAW_VIEW` L80-137) | no (single static map assuming post-P.L. 119-21 law) | Review every preset if new law entered the baseline. Update `STATUS_AS_OF`, `POLICY_STATUS_MAP`, and `CURRENT_LAW_VIEW` (including the hard-coded `"February 2026"` string at `current_law_view.py:121`). |
| PTC baseline, enrollment, and channels | `fiscal_model/ptc.py` (`PTC_BASELINE_PATH` L191-196, `PTC_BASELINE_VINTAGE` L202, `PTC_BASELINE_VINTAGE_LABELS` L205-208, `PTC_CHANNELS_PATH` L297-302, `PTC_ENROLLMENT_PATH` L307-312) | partly (`cbo_premium_tax_credit_baseline.csv` and `cbo_marketplace_enrollment.csv` have a `vintage` column, `cbo_ptc_offsetting_channels.csv` has no vintage column) | If a new edition of the PTC baseline and enrollment tables is added on the release date, append rows for the new vintage, add a label to `PTC_BASELINE_VINTAGE_LABELS`, and update `PTC_BASELINE_VINTAGE`. Moving it changes PTC scores and requires a pre-registered lane. |
| Payroll covered-earnings base | `fiscal_model/payroll.py` (`COVERED_EARNINGS_DATA_FILE` L188-193), `fiscal_model/data_files/payroll/covered_earnings_base.csv` | no (single CSV with no vintage column, pinned in header to CBO February 2024 wages) | Unchanged unless a pre-registered lane adds vintage keying or updates the wage path. |
| Tax expenditure cap indexation | `fiscal_model/tax_expenditure_distributions.py` (`BASELINE_ASSUMPTION_FIRST_YEAR` L104, `CAP_INDEXATION_VINTAGE` L115, `STATUTORY_MFJ_BRACKETS_2025` L87-95) | partly (`CAP_INDEXATION_VINTAGE` names a vintage, currently `BaselineVintage.CBO_FEB_2024`, and statutory brackets are a single constant) | Unchanged unless a pre-registered lane moves cap indexation onto the new baseline. |
| OLG initial debt-to-GDP | `fiscal_model/models/olg/parameters.py` (`OLGParameters.initial_debt_gdp` L111-112, `0.990`, comment cites CBO February 2026) | no (single dataclass float default) | Update `initial_debt_gdp` and comments (L32, L111-112) to the new baseline's starting debt-to-GDP ratio if the OLG calibration rolls with the baseline. |
| Freshness calendar and health check | `fiscal_model/data/freshness.py` (`CBO_VINTAGE_PUBLICATION_DATES` L83-87, `_UNBUNDLED_CBO_RELEASES` L93), `fiscal_model/health.py` (`check_health` L127, baseline block L148-166) | yes (`CBO_VINTAGE_PUBLICATION_DATES` keyed by vintage key string) | Add the release date to `_UNBUNDLED_CBO_RELEASES` if ingestion waits after publication. At rollover, add the new vintage key and the release date to `CBO_VINTAGE_PUBLICATION_DATES` and remove it from `_UNBUNDLED_CBO_RELEASES`. |
| Generated validation evidence report | `fiscal_model/validation/current_evidence.py` (`EVIDENCE_PATH` L41-46, `_VINTAGE_FIELDS` L88-96), `fiscal_model/data_files/validation/current_evidence.json` (L40-42), `scripts/build_current_evidence.py` | no (one committed JSON for the live deployment, populated from `check_health()`) | Regenerate with `python scripts/build_current_evidence.py`. Updates `data_vintages.cbo_baseline_vintage`, `cbo_baseline_vintage_key`, and any moved validation tier stats. |
| Exported baseline JSON for web | `scripts/export_static.py` (`baseline_payload` L171-205), `site_data/baseline.json`, `web/lib/baseline.ts` (`BaselineFile` L12-17) | no (single exported file, and `baseline_payload` hard-codes `"cbo_feb_2026"`, `range(2026, 2036)`, `"February 2026"`, and `"FY2026-2035"` at L178-203) | Update the hard-coded vintage key, year range, `vintage_label`, and `window` in `scripts/export_static.py:baseline_payload` (or wire them to `CBOBaseline` and `APP_DEFAULT_START_YEAR`), then re-run `scripts/export_static.py`. |
| Exported manifest and changes feed | `scripts/export_static.py` (`export` L845-846 and L883-931, `changes_between` L712-766, `scores_date` L642-650), `site_data/manifest.json`, `site_data/changes.json`, `web/lib/changes.ts` (`CHANGE_REASONS` L129-176) | no (single manifest for current export, populated dynamically from scored presets) | Re-run `scripts/export_static.py`. `manifest.json` updates `baseline_vintages`, `budget_windows`, `scores_fingerprint`, and `scores_date`. `changes.json` appends a `kind: "baseline"` data item and moved `kind: "preset"` items. Add a reason per moved preset in `web/lib/changes.ts:CHANGE_REASONS`. |
| Frozen link token and refusal (Python) | `fiscal_model/ui/share_links.py` (`baseline_vintage_token` L206-224), `fiscal_model/ui/frozen_links.py` (`frozen_refusal` L192-236, `frozen_build_refusal`, `_vintage_name` L290-300), `components/results.py` (`resolve_baseline_vintage` L235-248), `fiscal_model/ui/tabs/results_summary.py` (`DEFAULT_BASELINE_VINTAGE` L88) | no (compares URL token against the single live deployment vintage) | Live token updates automatically from `get_health_snapshot()`. Update fallback `DEFAULT_BASELINE_VINTAGE` in `results_summary.py:88`. Old frozen links carrying `baseline=february2026` or `baseline=feb2026` are refused on mismatch. |
| Frozen link token and refusal (web) | `web/lib/frozen.ts` (`vintageToken` L7-11, `frozenFrom`, `frozenQuery`, `frozenRefusal` L22-31), `web/components/Tailor.tsx` (L119-123, L502-538) | no (compares URL token against `result.baseline_vintage` returned by `/api/score`) | Updates automatically when the API returns the new vintage. Old frozen Tailor links are refused on mismatch with a message naming both vintages. |
| Immutable snapshots | `scripts/site_snapshots.py` (`SNAPSHOT_SCHEMA` L52, `snapshot_content` L247-292, `snapshot_payload`, `write_snapshot` L431-456, `verify`), `site_data/snapshots/<scores_date>-<fingerprint>.json` | yes (each snapshot file stores `baseline_vintages`, `budget_windows`, per-preset `baseline_vintage` and `budget_window`, and `validation.data_vintages`) | Never edit old snapshot files. `scripts/export_static.py` appends a new snapshot chained to the previous `id` and `sha256`. |

## What is pinned to the old baseline and stays there

These artifacts and rows represent past runs, locked assignments, or published estimates anchored to an earlier window or baseline. They do not roll forward with the site's default baseline. Where something does not record or display its baseline, the row says so.

| Pinned artifact | Where it records the baseline or window | Visible to a reader on the page? | Behavior at rollover |
|---|---|---|---|
| Immutable site snapshots (`site_data/snapshots/*.json`) | `scripts/site_snapshots.py` writes top-level `baseline_vintages` and `budget_windows` (L282-283), per-preset `conventional.baseline_vintage` and `budget_window` (L158-159), and `validation.data_vintages` (L260). | Partly. The JSON API (`/api/v1/snapshots/{ref}`) serves those fields, but the snapshots table on `/data` (`web/app/data/page.tsx:71-101`) shows only `Scores date`, `Snapshot`, `Presets`, `Commit`, and `sha256`, with no baseline or window column. | Old snapshots remain untouched and hash-chained (`scripts/site_snapshots.py:440-445` raises `SnapshotConflict` on overwrite). A new snapshot is appended for the new baseline. |
| Ordinary share links with `v=` (`web/lib/share.ts`) | `v=<scores_date>-<fingerprint>` (`web/lib/share.ts:18-23`) links to the snapshot id on `/data`. It does not carry a baseline name in the query string itself. | Yes, indirectly. `web/components/StaleLink.tsx:7-19` compares `v=` to the live manifest and shows a stale-link notice linking to `/changes`. | Old share links open the new figures under the stale-link banner. The reader can fetch the cited figures from the snapshot matching `v=`. |
| Frozen assignment links on Streamlit (`fiscal_model/ui/frozen_links.py`) | Query parameter `baseline=<token>` built by `fiscal_model/ui/share_links.py:baseline_vintage_token` (L206-224). | Yes. `frozen_links.py:frozen_refusal` (L192-236) and `frozen_build_refusal` refuse to score on mismatch and display an error naming both the assignment's baseline and the deployment's baseline. | Old frozen links stop scoring after rollover and print the refusal notice. |
| Frozen assignment links on web (`web/lib/frozen.ts`) | Query parameter `baseline=<token>` built by `web/lib/frozen.ts:frozenQuery` (L34-39) and checked by `frozenRefusal` (L22-31) in `web/components/Tailor.tsx:119-123`. | Yes on `/tailor` (`Tailor.tsx:119-123` shows the refusal message and renders no score). On `/build`, `web/components/PackageBuilder.tsx` does not import `web/lib/frozen.ts`, so frozen Build links are not checked or locked on the Next.js site. | Old frozen Tailor links are refused with an error naming both vintages. |
| Pre-registered (Tier 1) rows pinned to a vintage and window (`fiscal_model/validation/cbo_scores.py`) | `CBOScore.scoring_vintage` (L141), `scoring_window_first_year` (L152), `corporate_receipts_vintage` (L172), `budget_window`, and `baseline_year`. The 2018, 2020, 2022, and 2024 CBO Options rows set `scoring_vintage="cbo_feb_2024"` and their own window (`cbo_scores.py`, 37 rows between L1178 and L2261). | Partly. `web/components/audit/Benchmarks.tsx:41` prints `budget_window` (attached by `api.py:_benchmark_window`, L1391-1402), but `ScorecardEntry` (`fiscal_model/validation/scorecard.py:104-195`) has no `scoring_vintage` field. The `/audit` header (`web/app/audit/page.tsx:58`) prints only the site's current `manifest.baseline_vintages`, not each row's pinned vintage. | Pinned Tier 1 rows stay on their declared `scoring_vintage` and `scoring_window_first_year`. Seven runnable Tier 1 rows omit `scoring_vintage` (`biden_high_income_tax` L346, `biden_capital_gains_39` L417, `treasury_capgains_39_plus_stepup_elim` L518, `illustrative_1pp_all` L559, `ssfa_wep_gpo_repeal_outlays` L2303, `fra_2023_discretionary_caps` L2330, `iija_2021_discretionary` L2360) and inherit the live default baseline (`fiscal_model/validation/core.py:1884-1892`), so they move at rollover unless pinned in a pre-registered lane. |
| P.L. 119-21 specialized validation rows (`fiscal_model/validation/specialized_pl119_21.py`) | Hard-pins `PL119_21_VINTAGE = BaselineVintage.CBO_JAN_2025` (L78) and `_SCORER_START_YEAR = 2025` (L84). | Partly. `/audit` shows `budget_window` (`Benchmarks.tsx:41`), not `PL119_21_VINTAGE`. | Stays on `CBO_JAN_2025` and FY2025-2034 across a rollover. |
| Other Tier 2 specialized validation rows (`fiscal_model/validation/specialized_*.py`) | Each runner sets `start_year` (`2025`, `2026`, or `policy.start_year`) in `specialized_tcja.py:44`, `specialized_business.py:48,168`, `specialized_household.py:28,161,265`, `specialized_benefits.py:48,153`, `specialized_capital_gains.py:48`, and `specialized_sectoral.py:85,138`. None passes `vintage=` to `FiscalPolicyScorer` (only `ss_donut_250k` in `scenarios.py:575` pins `cap_schedule_vintage="cbo_feb_2024"`). | Partly. `/audit` shows `budget_window` where recorded, not `scoring_vintage`. | Any specialized runner whose policy reads `baseline` or default `cbo_tax_parameters` inherits the new default vintage at rollover. |
| Sealed check rows (`fiscal_model/validation/sealed.py`) | Pins `SEALED_VINTAGE = "cbo_feb_2026"` (L60) and `TF_OPTIONS_3_WINDOW_FIRST_YEAR = 2027` (L65) on all four `SEALED_CASES`, with `budget_window="CY2027-2036"`. | Partly. `web/components/audit/SealedChecks.tsx:15-16,36` prints `CY2027-2036` and fiscal `2027-2036`, but `scripts/sealed_battery.py:38-48` and `scripts/site_snapshots.py:193-205` (`SEALED_ROW_KEYS`) drop `scoring_vintage`, so the reader cannot see `cbo_feb_2026` on `/audit`. | Stays on `cbo_feb_2026` and FY2027-2036 across a rollover. |
| Published estimates with their own windows (`benchmark_sources.py`, `app_data.py`, `credibility.py`) | `BenchmarkSource.window` (`fiscal_model/validation/benchmark_sources.py:132`) feeds `OwnRow.window` and `ResultCredibility.own_row_window` (`fiscal_model/validation/credibility.py:716,790`). `BenchmarkSource` has no baseline-vintage field. | Partly. Explore (`web/app/explore/[id]/page.tsx:94-95,138`) and Build (`web/components/PackageBuilder.tsx:454-462`) show the published score's `window` via `web/lib/identity.ts:170`, but `estimateIdentity` sets `baseline: ""` for `kind === "published"` (L171), so the published estimate's baseline vintage is not shown. | Published estimates keep their original numbers and windows. If the site's window moves, Build suppresses percentage gaps where windows differ (`PackageBuilder.tsx:438-440`). |
| Pre-2025-law archived presets (`policy_status.py`, `current_law_view.py`) | `PolicyStatus.pre_2025_law=True` (`fiscal_model/policy_status.py:57`) and `CURRENT_LAW_VIEW` (`fiscal_model/current_law_view.py:80-137`). | Yes. `web/lib/lawStatus.ts:31-34` (`baselineEyebrow`) and `web/lib/identity.ts:246-250` (`againstPre2025Law`) replace the current baseline label with `"scored against pre-2025 law"`. | Stays archived under pre-2025 law. Re-check the `CURRENT_LAW_VIEW` entry at `current_law_view.py:121`, which names `"February 2026"` verbatim. |
| Classroom exercises (`classroom/assignments/*.yaml`) | The YAML schema (`classroom/engine.py:209-266`, `AssignmentLoader._parse`) and web export (`classroom/web.py`) have no baseline or vintage field. Only `laffer_curve.yaml` (L73, L88, L124, L224, L255) and `trade_tariff.yaml` (L76) name `"February 2026"` in prose. | No, except where prose in `laffer_curve.yaml` and `trade_tariff.yaml` states it. `web/components/Classroom.tsx` prints no baseline vintage on the assignment page or the printable submission (L300-353). | `RelativeValidator` (`classroom/engine.py:496-590`) checks student answers live against `APP_DEFAULT_START_YEAR` and the live baseline, so live grading moves while hard-coded worked numbers in YAML prompts, hints, and `range_check` bounds stay on the old baseline until edited by hand. |

## Hard-coded mentions

The tables below list the literal mentions of the baseline and its window that a rollover has to decide about. They are not every mention. On 2026-12-07 (commit `eb1e586`) this search matched 174 files:

```
grep -rIl -i -E "february 2026|feb 2026|feb2026|february2026|cbo_feb_2026|FY2026-2035|FY2026-FY2035" \
  --exclude-dir=node_modules --exclude-dir=.next --exclude-dir=test_output --exclude-dir=.git \
  --exclude-dir=snapshots --exclude-dir=presets --exclude-dir=views .
```

Of those, 40 are planning notes, 38 are Python tests and 13 are web tests. Most of the rest that are not listed below are published-estimate records and comments that describe a past figure and stay as they are. `docs/METHODOLOGY.md` and a few other files write the window with an en dash, so search for that spelling too. Run the search again at rollover and account for anything new.

### Engine and scripts

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `fiscal_model/baseline.py` | L25, L46, L241, L302, L338, L344, L389-419, L647, L661, L695, L910-935 | `CBO_FEB_2026 = "cbo_feb_2026"`, `APP_DEFAULT_START_YEAR = 2026`, `"February 2026"`, `start_year = 2026`, Feb 2026 fallback assumptions and base levels | Keep `CBO_FEB_2026` entries for the historical vintage. Add new vintage entries and switch defaults (`APP_DEFAULT_START_YEAR`, `CBOBaseline.__init__`, `EconomicAssumptions`, `_use_hardcoded_fallback`). |
| `fiscal_model/cbo_tax_parameters.py` | L66 | `DEFAULT_BASELINE_VINTAGE = "cbo_feb_2026"` | Update to the new vintage key when switching default. |
| `fiscal_model/ptc.py` | L202, L207 | `PTC_BASELINE_VINTAGE = "cbo_feb_2026"`, `"February 2026"` | Keep the February 2026 label. Update `PTC_BASELINE_VINTAGE` only if new PTC baseline data is added in a pre-registered lane. |
| `fiscal_model/current_law_view.py` | L121 | `"This model, on CBO's February 2026 baseline"` | Update to the new baseline label (or derive dynamically). |
| `fiscal_model/models/olg/parameters.py` | L32, L111-112 | `"CBO February 2026"` comment and docstring on `initial_debt_gdp` | Update if `initial_debt_gdp` is updated to the new baseline. |
| `fiscal_model/data/freshness.py` | L86 | `"cbo_feb_2026"` in `CBO_VINTAGE_PUBLICATION_DATES` | Keep the old entry. Add the new vintage key and the release date. |
| `fiscal_model/app_data.py` | L944, L953, L1222 | `"FY2026-2035"` (published score descriptions), `"CBO's February 2026 baseline projects 13.4 million..."` (L953) | Keep L944 and L1222 because they cite published estimates. Update L953 if `PTC_BASELINE_VINTAGE` moves. |
| `fiscal_model/validation/sealed.py` | L60 | `SEALED_VINTAGE = "cbo_feb_2026"` | Keep pinned. Sealed rows must not move. |
| `fiscal_model/validation/public_limitations.py` | L83-85, L121-123 | `"FY2026-2035"`, `"CBO's February 2026 baseline"` in `top-rate-39-6` and `tcja-full-extension` | Update to the new window and baseline label. |
| `fiscal_model/validation/cbo_scores.py` | L1007, L1023-1025, L1046, L1065, L1083, L1105, L1131 | `"2026-2035"`, `"CBO Feb 2026 baseline"` in notes and `budget_window` of historical 2025/2026 records | Keep as historical record of published estimates. |
| `fiscal_model/data_files/validation/current_evidence.json` | L40-41 | `"cbo_baseline_vintage": "February 2026"`, `"cbo_baseline_vintage_key": "cbo_feb_2026"` | Regenerate via `python scripts/build_current_evidence.py`. |
| `scripts/fetch_cbo_baseline.py` | L155-172, L194-198, L643 | `"cbo_feb_2026"` in `VINTAGES`, `DIGESTS`, and `cross_check_bfm` (L643) | Keep existing entries. Add new vintage entry and review L643. |
| `scripts/fetch_cbo_tax_parameters.py` | L129-138, L156, L168 | `"cbo_feb_2026"` in `VINTAGES`, `DIGESTS`, `PERMANENT_RATES` | Keep existing entries. Add new vintage entry. |
| `scripts/fetch_cbo_income_detail.py` | L102-109, L119 | `"cbo_feb_2026"` in `VINTAGES`, `DIGESTS` | Keep existing entries. Add new vintage entry. |
| `fiscal_model/assistant/knowledge_search.py` | L161 | Fallback window `"FY2026-2035"` when a preset carries none | Update the fallback to the new window. |
| `scripts/ordinary_base_decomposition.py` | L116 | Fallback vintage key `"cbo_feb_2026"` | Update the fallback, or pass the vintage. |
| `scripts/export_static.py` | L178, L191, L202, L203 | `vintage = "cbo_feb_2026"`, `range(2026, 2036)`, `"February 2026"`, `"FY2026-2035"` in `baseline_payload` | Update to new vintage and window (or read from `CBOBaseline` and `APP_DEFAULT_START_YEAR`). |
| `site_data/baseline.json` | L2-4, L7-65 | `"cbo_feb_2026"`, `"February 2026"`, `"FY2026-2035"`, years `2026` to `2035` | Regenerate via `python scripts/export_static.py`. |
| `site_data/manifest.json` | L3-4 | `"February 2026"`, `"FY2026-2035"` | Regenerate via `python scripts/export_static.py`. |

### Streamlit UI

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `fiscal_model/ui/tabs/results_summary.py` | L88, L97 | `DEFAULT_BASELINE_VINTAGE = "CBO Feb 2026"`, docstring `"FY2026-FY2035"` | Update `DEFAULT_BASELINE_VINTAGE` to the new vintage fallback. |
| `fiscal_model/ui/tabs/methodology.py` | L206, L242 | `"CBO Budget and Economic Outlook, Feb 2026"`, `"CBO Feb 2026 baseline"` | Update to the new vintage (or read from `current_evidence.data_vintages()`). |
| `components/results.py` | L104, L236 | Docstrings `"FY2026-FY2035"`, `"CBO Feb 2026"` | Comment only. Runtime code reads `get_health_snapshot()`. |
| `components/chrome.py` | L11 | Docstring `"CBO Feb 2026"` | Comment only. Runtime pill reads `get_health_snapshot()`. |
| `fiscal_model/ui/share_links.py` | L206-224 | Docstring example `"CBO Feb 2026"` to `"feb2026"` | Comment only. Runtime function slugifies live vintage. |
| `fiscal_model/ui/controller_utils.py` | L204 | `"CBO Feb 2026 economic assumptions"` in displayed text | Update to the new vintage (or read the live vintage). |
| `fiscal_model/ui/tabs_controller.py` | L502 | `"CBO Feb 2026"` in the data caption | Update to the new vintage (or read the live vintage). |
| `fiscal_model/ui/preset_validation.py` | L178, L197 | `"FY2026-2035"` in an explanation of a window difference | Re-read the explanation against the new window and update it. |
| `app_pages/build.py` | L25 | Docstring example `baseline=february2026` | Comment only. |

### Web

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `web/app/methods/page.tsx` | L132 | `"0.244 in 2025 falling to 0.241 in 2035"` (tariff offset path) | Keep unless the tariff model path is updated. Baseline vintage on L180 is read dynamically from `evidence.json`. |
| `web/components/PackageBuilder.tsx` | L44 | Comment `"FY2026-2035"` | Comment only. Runtime reads `manifest().budget_windows[0]`. |
| `web/lib/identity.ts` | L66-75 | Comment example `"February 2026"` to `"CBO Feb 2026 baseline"` | Logic is dynamic for any `"<Month> <Year>"` string. No code change needed. |

### Classroom

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `classroom/assignments/laffer_curve.yaml` | L73, L88, L124, L224, L255 | `"February 2026 baseline"` plus worked scores (`-$272.3B`, `-$136.2B`, `-$178.0B`, `-$890.2B`, `tau = 0.367`, `a = 2.386`) | Recompute worked figures on the new baseline and update the prose label and numbers. |
| `classroom/assignments/trade_tariff.yaml` | L76 | `"The CBO February 2026 baseline incorporates enacted tariffs at ~$270B/year."` | Update to the new baseline's tariff note and figure. |
| `classroom/assignments/tcja_analysis.yaml` | L37 | `"over 10 years (2026-2035)"` (describing CBO's pre-2025 TCJA extension estimate) | Review whether to keep as a historical pre-2025-law exercise and label it explicitly, or refresh worked hints. |
| `classroom/assignments/olg_generational.yaml` | L38, L140 | `"2035"` (Social Security trust fund depletion year, not budget window) | Keep unless the depletion year in `fiscal_model/social_security/` changes. |
| `classroom/assignments/` (`deficit_financing.yaml`, `distributional_incidence.yaml`, `progressive_vs_flat.yaml`, `values_to_budget.yaml`) | `deficit_financing.yaml` L108, L158-163, L229, L246, `distributional_incidence.yaml` L93-94, `progressive_vs_flat.yaml` L88, `values_to_budget.yaml` L116-121 | No literal vintage string, but quote baseline macro levels (`$30T GDP`, `$36T debt`, `$1.8T deficit`, `$11.7T` deficit gap) and model scores (`-$1.3T`) | Re-check against the new baseline and `site_data/values.json` (`gap_billions`), and update `hints` and `range_check` bounds if they drift. |

### Assistant knowledge

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `fiscal_model/assistant/knowledge/cbo_baseline_2026.md` | L3, L9, L11, L67 | `"CBO February 2026"`, `"cbo_feb_2026"`, plus outdated `"FY2025-2034"`, `$28.7T`, and pre-2025 TCJA sunset prose (L17-42) | Replace or supersede with a new snapshot for the new baseline, and update `year:` and `source:` frontmatter. |
| `fiscal_model/assistant/tools.py` | L189 | Tool schema docstring example `'cbo_feb_2026'` | Update example string if desired. Runtime tool reads live baseline. |

### Docs

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `docs/METHODOLOGY.md` | L57, L83, L92, L103-111, L115 | `"FY2026-FY2035"`, `"February 2026"`, `"$23,143.30B"` | Update live baseline table and Overview (L57, L88-111) to the new default vintage and window. |
| `docs/VALIDATION.md` | L34, L36, L38 | Historical Lane R1 narrative mentioning `"February 2026"` and `"FY2026-2035"` | Keep dated historical notes. Update live headline sentences pinned by `tests/test_current_evidence.py` if any tier moves. |
| `docs/CHANGELOG.md` | L24 | Historical entry for 2026-09-29 mentioning `"February 2026"` | Keep historical entries untouched. Prepend a new rollover entry. |
| `README.md` | L82, L100 | Frozen link examples carrying `baseline=february2026` | Update example URLs to the new baseline token, and update live tier headlines if `tests/test_current_evidence.py` flags them. |
| `CLAUDE.md` | L15, L53-56 | Live validation tier numbers and CI gate commands (pinned by `tests/test_current_evidence.py`) | Update live tier table and gate commands if any tier moves. |

### Tests

| File | Lines | Literal text | Rollover action |
|---|---|---|---|
| `tests/test_cbo_baseline_transcription.py` | L5, L32-35, L65-73, L99, L159, L164 | `BaselineVintage.CBO_FEB_2026`, `CBO_FEB_2026_TEN_YEAR_DEFICIT`, `start_year=2026` | Keep existing February 2026 assertions as regression tests. Add matching assertions for the new vintage. |
| `tests/test_baseline_vintage.py` | L5, L127, L144-164 | `BaselineVintage.CBO_FEB_2026` | Keep existing assertions. Add assertions for the new vintage. |
| `tests/test_export_static.py` | L322 | Default helper argument `vintages=("February 2026",)` | Test fixture only. Keep or update if needed. |
| `tests/test_frozen_links.py` | L64-68 | Comment `"february2026"`. Runtime reads `baseline_vintage_token()` dynamically | No change required unless token format changes. |
| `web/lib/frozen.test.ts` | L6-7, L11-15, L21-23 | `"February 2026"`, `"CBO Feb 2026"`, `"feb2026"`, `"february2026"` | Pure unit tests of the codec. Keep as unit fixtures. |
| `web/lib/changes.test.ts` | L19 | Fixture `"February 2026"` | Keep fixture. Note L48-55 tests live `site_data/changes.json` against `CHANGE_REASONS` and fails until new moved presets have reasons. |
| `web/lib/identity.test.ts` | L17, L24, L41, L49, L98, L111, L114 | Asserts `"FY2026-2035"` and `"CBO Feb 2026 baseline"` against live `site_data/presets/*.json` | Update assertions at L17, L24, and L98 when `site_data/presets/` moves to the new window and baseline. |

## The rollover checklist

Follow these steps in order. Any step that moves a preset score, a benchmark gap, or an error band requires a pre-registered lane in `planning/lanes/` before code or data defaults change.

1. **Record the release as unbundled if ingestion waits.**
   - Files: `fiscal_model/data/freshness.py` (`_UNBUNDLED_CBO_RELEASES`, L93).
   - Action: Append the release date to `_UNBUNDLED_CBO_RELEASES` so `fiscal_model/health.py` flags the current baseline as stale until the rollover lands.
   - Done when: the baseline reads as superseded. `evaluate_cbo_baseline` in `fiscal_model/data/freshness.py` returns `STALE` once a later release date is on the calendar, and `check_health()` then marks the baseline component `degraded`. Expect `python scripts/check_readiness.py --strict` to stop passing until step 6 clears the entry.

2. **Verify and record the final snapshot on the old baseline before switching.**
   - Files: `site_data/manifest.json`, `site_data/snapshots/`.
   - Action: Run `python scripts/site_snapshots.py --verify` and record the current head snapshot id (`<scores_date>-<scores_fingerprint>` from `site_data/manifest.json`) so old-baseline citations have a recorded final anchor. If cutting an archival GitHub release and Zenodo DOI for the old baseline, run the Data release workflow described in `docs/DATA_RELEASES.md` (L21-27).
   - Done when: `python scripts/site_snapshots.py --verify` exits 0 and `pytest tests/test_site_snapshots.py -q` passes.

3. **Pre-register a rollover lane before moving any score, benchmark, or band.**
   - Files: new file in `planning/lanes/` (follow the pattern in `planning/lanes/R1_baseline_transcription.md`, `planning/lanes/FIX_baseline_corporate_path.md`, and `planning/lanes/BET1_law_baseline_switch.md`).
   - Action: Write the lane document before editing defaults or scoring code. List every preset whose conventional or dynamic figure will move, every validation row whose benchmark gap will move (including the seven Tier 1 rows in `cbo_scores.py` with `scoring_vintage=None` and any Tier 2 specialized rows inheriting the default baseline), every class band that will shift, whether any validation rows will be pinned to an earlier vintage instead of moving, and the falsification conditions.
   - Done when: The lane file is committed in `planning/lanes/` before any default-switching commit.

4. **Transcribe the new CBO tables with provenance.**
   - Files: `scripts/fetch_cbo_baseline.py`, `scripts/fetch_cbo_tax_parameters.py`, `scripts/fetch_cbo_income_detail.py`, `fiscal_model/data_files/cbo_baseline/` (`cbo_budget_baseline.csv`, `cbo_economic_baseline.csv`, `PROVENANCE.csv`, `sources/`), `fiscal_model/data_files/cbo_tax_parameters/` (`cbo_tax_parameters.csv`, `PROVENANCE.csv`), `fiscal_model/data_files/cbo_income_detail/` (`cbo_income_detail.csv`, `PROVENANCE.csv`, `sources/`). If included in the lane, also `fiscal_model/data_files/corporate/cbo_corporate_receipts.csv` and `fiscal_model/data_files/ptc/` (`cbo_premium_tax_credit_baseline.csv`, `cbo_marketplace_enrollment.csv`).
   - Action: Pin the upstream commit SHA and per-file SHA-256 digests in each fetch script. Run `python scripts/fetch_cbo_baseline.py --save-sources`, `python scripts/fetch_cbo_tax_parameters.py`, and `python scripts/fetch_cbo_income_detail.py` (which writes `sources/` automatically at L304-307). Confirm each `PROVENANCE.csv` records the new vintage row.
   - Done when: `python scripts/fetch_cbo_baseline.py --offline-check`, `python scripts/fetch_cbo_tax_parameters.py --check`, and `python scripts/fetch_cbo_income_detail.py --offline-check` all exit 0.

5. **Add the new vintage alongside existing vintages without switching defaults yet.**
   - Files: `fiscal_model/baseline.py` (`BaselineVintage`, `VINTAGE_SOURCE_DOCUMENT`, `_ASSUMPTION_FIRST_YEAR`, `_HAND_ENTERED_ASSUMPTIONS`, `_VINTAGE_CORPORATE_BASE_LEVELS`, `CBOBaseline.baseline_vintage_date`), `fiscal_model/data/freshness.py` (`CBO_VINTAGE_PUBLICATION_DATES`), `tests/test_cbo_baseline_transcription.py`, `tests/test_baseline_vintage.py`.
   - Action: Register the new enum member, citation, fallback assumption array, corporate base level, label, and the release date in `CBO_VINTAGE_PUBLICATION_DATES`. Add tests confirming the new vintage reproduces CBO's published ten-year deficit and year-by-year lines.
   - Done when: `pytest tests/test_cbo_baseline_transcription.py tests/test_baseline_vintage.py -q` passes with all prior vintage tests still green.

6. **Decide and switch the default vintage, budget window, and law-status assumptions.**
   - Files: `fiscal_model/baseline.py` (`APP_DEFAULT_START_YEAR`, `CBOBaseline.__init__`, `EconomicAssumptions`, `_use_hardcoded_fallback`), `fiscal_model/cbo_tax_parameters.py` (`DEFAULT_BASELINE_VINTAGE`), `scripts/export_static.py` (`baseline_payload`, L171-205), `fiscal_model/data/freshness.py` (clear `_UNBUNDLED_CBO_RELEASES`). Conditionally, as specified in the lane: `fiscal_model/corporate.py` (`CORPORATE_RECEIPTS_VINTAGE`), `fiscal_model/ptc.py` (`PTC_BASELINE_VINTAGE`, `PTC_BASELINE_VINTAGE_LABELS`), `fiscal_model/models/olg/parameters.py` (`initial_debt_gdp`), `fiscal_model/policy_status.py`, `fiscal_model/current_law_view.py`, and `fiscal_model/validation/cbo_scores.py` (if pinning rows that currently leave `scoring_vintage=None`).
   - Action: Flip the default vintage and, if the ten-year window rolls forward, bump `APP_DEFAULT_START_YEAR` and `CBOBaseline.__init__` `start_year` (leaving `BaselineProjection.start_year`, `FiscalPolicyScorer.__init__`, `Policy.start_year`, and `DEFAULT_VALIDATION_START_YEAR` at `2025` unless the lane states otherwise). Update `baseline_payload` in `scripts/export_static.py` so `site_data/baseline.json` matches the new vintage and window.
   - Done when: `pytest tests/test_baseline.py tests/test_baseline_vintage.py tests/test_cbo_baseline_transcription.py -q` passes.

7. **Re-score, regenerate validation evidence, and check all accuracy gates.**
   - Files: `fiscal_model/data_files/validation/current_evidence.json`, and if gates re-derive per `.github/workflows/validation-dashboard.yml`: `.github/workflows/validation-dashboard.yml`, `CLAUDE.md`, `README.md`, `docs/VALIDATION.md`, `docs/METHODOLOGY.md`.
   - Action: Run `python scripts/build_current_evidence.py`, `python scripts/run_validation_dashboard.py`, `python scripts/cold_holdout.py --max-mean-error 15 --min-within-25pct 40`, the per-class `python scripts/cold_holdout.py --max-class-mean-error ...` gate from `.github/workflows/validation-dashboard.yml`, `python scripts/run_loo.py --donor-matrix --max-mean-error 75`, and `python scripts/sealed_battery.py`. Compare every moved figure against the pre-registered lane. If any tier headline moved, update the pinned sentences in `README.md`, `CLAUDE.md`, `docs/VALIDATION.md`, and `docs/METHODOLOGY.md`.
   - Done when: `python scripts/build_current_evidence.py --check` exits 0 and `pytest tests/test_current_evidence.py tests/test_ci_workflow.py -q` passes.

8. **Export static site data and verify the new snapshot.**
   - Files: `site_data/` (`baseline.json`, `manifest.json`, `changes.json`, `presets/`, `views/`, `validation/`, `build-catalog.json`, `values.json`, `classroom/`, and a new file in `site_data/snapshots/`).
   - Action: Run `python scripts/export_static.py`. Confirm `site_data/manifest.json` lists the new `baseline_vintages` and `budget_windows`, that a new snapshot file was appended to `site_data/snapshots/` pointing to the old final snapshot's `id` and `sha256`, and that no old snapshot file changed.
   - Done when: `python scripts/site_snapshots.py --verify` exits 0 and `pytest tests/test_export_static.py tests/test_site_snapshots.py -q` passes.

9. **Update frozen link handling and verify what an old frozen link shows.**
   - Files: `fiscal_model/ui/tabs/results_summary.py` (`DEFAULT_BASELINE_VINTAGE`, L88), `fiscal_model/ui/frozen_links.py` (`_vintage_name`, L290-300 if new month format needs parsing), `README.md` (L82, L100 example URLs).
   - Action: Update the fallback vintage string in `results_summary.py`. Verify that an old frozen link carrying `baseline=february2026` (or `baseline=feb2026`) is refused rather than rescored. On Streamlit (`fiscal_model/ui/frozen_links.py:192-236`), the page scores nothing and shows an error naming both the old baseline the link requires and the new baseline the deployment serves. On web `/tailor` (`web/lib/frozen.ts:22-31`, `web/components/Tailor.tsx:119-123`), the page displays the refusal message naming both vintages and hides the score.
   - Done when: `pytest tests/test_frozen_links.py -q` passes and `npm test` in `web/` passes `web/lib/frozen.test.ts`.

10. **Update classroom exercises that quote baseline or model numbers.**
    - Files: `classroom/assignments/laffer_curve.yaml`, `classroom/assignments/trade_tariff.yaml`, `classroom/assignments/tcja_analysis.yaml`, `classroom/assignments/deficit_financing.yaml`, `classroom/assignments/distributional_incidence.yaml`, `classroom/assignments/progressive_vs_flat.yaml`, `classroom/assignments/values_to_budget.yaml`, plus regenerated `site_data/classroom/*.json`.
    - Action: Recompute worked model numbers and baseline figures (including the deficit target gap in `values_to_budget.yaml` and the worked ETI figures in `laffer_curve.yaml`), update the baseline label in prompts and hints, and re-run `python scripts/export_static.py` so `site_data/classroom/` reflects the edits.
    - Done when: `pytest tests/test_export_static.py -k classroom -q` passes.

11. **Update hard-coded mentions across code, assistant knowledge, docs, and tests.**
    - Files: `fiscal_model/current_law_view.py` (L121), `fiscal_model/validation/public_limitations.py` (L83-85, L121-123), `fiscal_model/app_data.py` (L953 if PTC moved), `fiscal_model/ui/tabs/methodology.py` (L206, L242), `fiscal_model/assistant/knowledge/cbo_baseline_2026.md` (replace or add new baseline snapshot), `docs/METHODOLOGY.md`, `web/lib/identity.test.ts` (L17, L24, L98), plus any additional non-historical hits found by the repo-wide grep in "To check by hand".
    - Action: Update every live reference to the new vintage and window while leaving dated historical records untouched.
    - Done when: `pytest tests/test_public_limitations.py tests/test_current_evidence.py -q` passes and `npm test` in `web/` passes `web/lib/identity.test.ts` and `web/lib/data.test.ts`.

12. **Check the site's "What changed" page (`/changes`) and record move reasons.**
    - Files: `site_data/changes.json`, `web/lib/changes.ts` (`CHANGE_REASONS`, L129-176), `web/app/changes/page.tsx`.
    - Action: Inspect `site_data/changes.json` to confirm the `category: "data", kind: "baseline"` entry lists the old and new vintages and that every preset whose score moved past `CHANGE_THRESHOLD` (`0.005`) appears under `kind: "preset"`. Add a reason keyed by `<date>:<preset_id>` to `CHANGE_REASONS` in `web/lib/changes.ts` for every moved preset, since `web/lib/changes.test.ts` (L48-55) fails if any recent preset move lacks a reason.
    - Done when: `npm test`, `npm run typecheck`, and `npm run build` in `web/` all succeed.

13. **Update `docs/CHANGELOG.md` and `docs/DATA_RELEASES.md`, then run the full test and CI gates.**
    - Files: `docs/CHANGELOG.md`, `docs/DATA_RELEASES.md` (if release process or DOI notes change).
    - Action: Prepend a dated rollover entry to `docs/CHANGELOG.md` recording the final old-baseline snapshot id, the first new-baseline snapshot id, the pre-registered lane path, and every tier or preset move. If cutting a new Zenodo-archived release on the new baseline, follow `docs/DATA_RELEASES.md` (L21-38).
    - Done when all of the following pass:
      - `ANTHROPIC_API_KEY= python -m pytest tests/ -q`
      - `python scripts/check_readiness.py --strict`
      - `ruff check fiscal_model/ tests/ app.py api.py app_pages/ components/ classroom_app.py --output-format=github`
      - `mypy $(grep -v '^#' mypy.gate.txt | grep -v '^[[:space:]]*$')`
      - `pytest tests/test_app_entrypoints.py tests/test_ui_controller_smoke.py -q`
      - In `web/`: `npm test`, `npm run typecheck`, and `npm run build`.

## Gaps

Each line names one place that is not keyed by vintage today (blocking side-by-side multi-baseline serving) or one pinned item that fails to record or display its baseline.

- `fiscal_model/baseline.py` (`APP_DEFAULT_START_YEAR`, L46) and `fiscal_model/scoring_engine.py` (`FiscalPolicyScorer.__init__`, L122): the budget window is a single constant rather than a property keyed by `BaselineVintage`, so two baselines with different ten-year windows cannot be served side by side without passing `start_year` everywhere.
- `fiscal_model/cbo_tax_parameters.py` (`DEFAULT_BASELINE_VINTAGE`, L66): repeats the default vintage as a separate string literal instead of reading one shared default, so it can drift from `CBOBaseline`.
- `fiscal_model/behavioral_weight.py` (`_schedule_vintage`, L41-49): picks the first tax-parameter vintage containing `soi_year` rather than accepting the scored baseline vintage, so two baselines cannot use different bracket schedules for the same SOI year.
- `fiscal_model/corporate.py` (`CORPORATE_RECEIPTS_VINTAGE`, L211): hard-codes `cbo_feb_2024` for derived-mode app presets instead of following the active `CBOBaseline` vintage, and `cbo_corporate_receipts.csv` has no `cbo_feb_2026` block.
- `fiscal_model/payroll.py` (`COVERED_EARNINGS_DATA_FILE`, L188-193) and `fiscal_model/data_files/payroll/covered_earnings_base.csv`: store a single wage path from CBO February 2024 with no `vintage` column.
- `fiscal_model/ptc.py` (`PTC_CHANNELS_PATH` L297-302, `PTC_BASELINE_VINTAGE` L202): the offsetting channels CSV has no `vintage` column, and the module default is a separate hard-coded string decoupled from `CBOBaseline`.
- `fiscal_model/tax_expenditure_distributions.py` (`CAP_INDEXATION_VINTAGE` L115, `STATUTORY_MFJ_BRACKETS_2025` L87-95): hard-codes `BaselineVintage.CBO_FEB_2024` and a single year's statutory brackets instead of keying by active baseline.
- `fiscal_model/models/olg/parameters.py` (`OLGParameters.initial_debt_gdp`, L111-112): hard-codes one float (`0.990`) rather than reading the active baseline's initial debt-to-GDP ratio.
- `fiscal_model/policy_status.py` (`POLICY_STATUS_MAP`, L78-195) and `fiscal_model/current_law_view.py` (`CURRENT_LAW_VIEW`, L80-137): assume one current-law regime (post-P.L. 119-21) with no vintage key, so an older baseline cannot display its own law status.
- `scripts/export_static.py` (`baseline_payload`, L171-205): hard-codes `"cbo_feb_2026"`, `range(2026, 2036)`, `"February 2026"`, and `"FY2026-2035"` instead of reading the active `CBOBaseline` and `APP_DEFAULT_START_YEAR`, and exports only one `site_data/baseline.json`.
- `fiscal_model/ui/frozen_links.py` (`frozen_refusal`, L192-236) and `web/lib/frozen.ts` (`frozenRefusal`, L22-31): both assume one deployment baseline and refuse older links instead of routing a link to a selectable vintage.
- `web/components/PackageBuilder.tsx`: does not import `web/lib/frozen.ts`, so frozen Build assignment links (`?frozen=1&baseline=...`) are not checked or locked on the Next.js site even though `fiscal_model/ui/frozen_links.py` supports them on Streamlit.
- `web/app/data/page.tsx` (L71-101): the Frozen snapshots table omits `baseline_vintages` and `budget_windows`, so a reader cannot tell from the table alone which baseline a past snapshot used without opening its JSON.
- `fiscal_model/validation/scorecard.py` (`ScorecardEntry`, L104-195) and `web/components/audit/Benchmarks.tsx` (L18-50): neither records nor displays `scoring_vintage` per benchmark row, while `web/app/audit/page.tsx` (L58) prints one deployment baseline for the whole page.
- `fiscal_model/validation/cbo_scores.py` (L346, L417, L518, L559, L2303, L2330, L2360) and `fiscal_model/validation/specialized_*.py` (all runners except `specialized_pl119_21.py`): leave `scoring_vintage` unset and inherit `CBOBaseline`'s default vintage, so pinned historical benchmarks can silently drift at rollover.
- `scripts/sealed_battery.py` (L38-48), `scripts/site_snapshots.py` (`SEALED_ROW_KEYS`, L193-205), and `web/components/audit/SealedChecks.tsx`: omit `scoring_vintage` from `site_data/validation/sealed.json`, snapshots, and the `/audit` table even though `fiscal_model/validation/sealed.py` (L60) pins `SEALED_VINTAGE = "cbo_feb_2026"`.
- `fiscal_model/validation/benchmark_sources.py` (`BenchmarkSource`, L123-139) and `web/lib/identity.ts` (`estimateIdentity`, L171): published estimates record and display their `window`, but have no baseline-vintage field and render `baseline: ""`.
- `classroom/engine.py` (`AssignmentLoader._parse`, L209-266), `classroom/web.py`, and `web/components/Classroom.tsx` (L300-353): classroom assignments have no baseline-vintage field in YAML or JSON and print no baseline on the page or submission sheet, even when prompts and hints quote worked baseline figures.
- `fiscal_model/assistant/knowledge/cbo_baseline_2026.md` (L17-42): still quotes FY2025-2034 figures (`$28.7T` cumulative deficit and pre-2025 TCJA expiration) under a February 2026 title, with no automated test catching baseline drift in knowledge files.

## To check by hand

These were not settled when this document was written. Check each before starting a rollover:

- **Other assistant knowledge files (`fiscal_model/assistant/knowledge/`).** `CLAUDE.md` (L156) notes 23 Markdown files in that directory. The search above finds the literal strings only in `cbo_baseline_2026.md` and `eti_literature.md` (L97). The other files have not been read for ten-year totals or figures that come from the baseline.
- **Specialized policy modules not read in full.** Check `fiscal_model/tcja.py`, `fiscal_model/credits.py`, `fiscal_model/estate.py`, `fiscal_model/amt.py`, `fiscal_model/tax_expenditures.py`, `fiscal_model/trade.py`, `fiscal_model/international.py`, `fiscal_model/enforcement.py`, `fiscal_model/pharma.py`, `fiscal_model/climate.py`, `fiscal_model/spending_options.py`, `fiscal_model/social_security/`, and `fiscal_model/models/state/` to confirm whether any hard-codes a start year (`2026`), a baseline GDP or deficit path, or a vintage key.
- **Composer and Build target gap (`fiscal_model/composer/` and `fiscal_model/ui/tabs/deficit_target.py`).** Check how `gap_billions` in `site_data/values.json` and Build's target strip compute the baseline deficit-to-GDP gap, and confirm they read `CBOBaseline(start_year=APP_DEFAULT_START_YEAR)` dynamically rather than a hard-coded figure.
- **Bill tracker (`bill_tracker/`).** Check whether automated bill scoring (`auto_scores`) passes `APP_DEFAULT_START_YEAR` and the default baseline, and whether `bills.db` records the baseline vintage each automated score used.
- **Streamlit page modules (`app_pages/`) and remaining web pages (`web/app/`, `web/components/`).** `app_pages/*.py` and some Next.js routes have not been read in full (`/compare`, `/social-security`, `/states`, `/generations`, `/tracker`, `/ask`, `/contact`, `/privacy`, `web/components/HomeView.tsx`, `web/components/SiteChrome.tsx`). The search above finds no literal vintage or window string in them, but figures quoted in page copy would not match it.
- **Remaining validation and data files (`fiscal_model/data_files/validation/` and `fiscal_model/validation/`).** Check `fiscal_model/validation/cbo_distributions.py`, `distributional_validation.py`, `holdout.py`, `loo.py`, and `preregistered.py` (past L200) for any hard-coded baseline year or vintage assumption.
- **Tests not read (`tests/`).** Check all remaining files in `tests/` for hard-coded `"February 2026"`, `"cbo_feb_2026"`, `"FY2026-2035"`, or `2026` start-year assertions that fail when the default rolls over.
