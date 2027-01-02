# When CBO publishes a new projection

CBO publishes a new ten-year projection about once a year. The site, the API, Ask and
the older app read theirs through one switch, `LIVE_EDITION` in
[`fiscal_model/edition.py`](../fiscal_model/edition.py). This page says what follows
that switch, what doesn't, and what to do on the day. The plan behind it is
[`planning/lanes/REVIEW_new_cbo_edition.md`](../planning/lanes/REVIEW_new_cbo_edition.md).

## What moves

**The pages move.** Every score on a proposal page, and in Tailor, Compare, Build, Ask
and the API, starts from the new tables and covers the new ten years. The labels move
too, because pages and docstrings ask `edition_label()` for the name.

**The comparisons with published estimates stay.** They run on `COMPARISON_EDITION`, or
on an older projection that a row names itself. A new projection says nothing about how
close the calculator came to an estimate made on an older one. Each row records the
projection it ran on (`scored_baseline`), and a proposal page says so when that is not
the page's own. A row moves to a newer projection only when its estimate was made on
that one.

**Finished tests stay.** The blind tests, the sealed checks, the changelog, the errata
and the snapshots describe what was done on the day they were made.

**Old assignment links stop scoring.** A frozen link that names the old projection is
refused with a message, on the site and in the older app. That is on purpose: an answer
on the new projection would not be the one the class was given. A link that carries a
snapshot (`?v=`) goes on showing the figures it was made on, beside the new ones.

## Inputs with a schedule of their own

These come from other documents, so the switch leaves them alone. Look at each on the
day, and update one only from its own new edition.

| Input | Where | Where a newer one comes from |
|---|---|---|
| Health insurance subsidies (the ACA credits) | `data_files/ptc/`, `ptc.PTC_BASELINE_VINTAGE` | CBO and JCT's own tables, published apart from the projection |
| What the exclusion for employer health coverage costs, and how much of it is income tax | `data_files/tax_expenditures/employer_health_exclusion_cost.csv`, read through `TODAY` in `employer_health_limit.py` | CBO and JCT's tables on health insurance for the whole, and the Treasury's list of tax breaks for the split |
| The cost of the deductions for foreign income | `data_files/international/` | JCT's list, each December |
| What faster deductions for equipment save | `JCT_LISTS` in `bonus_depreciation.py`, each with its own projection | JCT's list, each December |
| What today's 1% tax on stock buybacks brings in | `rev_excise_stock_buybacks` in the receipts file. `buyback_tax.py` stops with an error if a projection has no such line. `RECEIVED` there holds fiscal year 2025, which only the comparison needs | CBO's detailed receipts, with each projection |
| CO2 from energy and energy prices, for the carbon tax | `data_files/energy/`, by `scripts/build_energy_inputs.py`, from EIA's spreadsheets and CBO's input file, each pinned by SHA-256. The price index follows the projection | EIA's Annual Energy Outlook, which came out in April in 2026, and CBO's [Carbon Price Model](https://github.com/US-CBO/carbon-price-model) on GitHub. A new outlook moves both pages and no comparison |
| What each clean-energy credit costs, before and since the law of July 2025 | `data_files/energy/clean_energy_credits.csv`, by `scripts/build_clean_energy_credits.py`, from two of the Treasury's spreadsheets, each pinned by SHA-256 | The Treasury's list of tax breaks, which came out in December in 2026. The older one is the last on the old law and ends with 2034. The archived pages repeat its last year for each year after that. The two live pages rest on the newer one, which ends with 2036 |
| Incomes and deductions by class of income | `data_files/irs_soi/`, tax year 2023 | The IRS's tables, on no fixed day. The README there says what to do. CBO's projection carries them forward |
| What people deduct for tips, overtime, car loans and their age | `data_files/deductions/claims_ty2025.csv`, by hand | The Treasury, for the returns of 2026. Who claims tips and overtime, by pay, is `tips_overtime_by_pay_2025.csv` beside it (`scripts/build_tips_overtime_by_pay.py`, from the Census Bureau's monthly files of 2025 and the Treasury's table of tips by occupation for 2023). The share of a tax year that arrives in the next fiscal year is the Joint Committee's (JCX-35-25) |
| The one yearly amount that is still typed in: ending the minimum tax on large companies | `TYPED_AMOUNT_YEAR` in `amt.py` | None. It is for fiscal 2026 and grows with the projection's economy from there |
| What the larger premium credits would cost in each year | `data_files/ptc/cbo_larger_credits_extension.csv`, by hand | CBO and JCT's estimate of September 2025 (publication 61734), until they publish another. It ends with 2035, and later years grow with their projection of today's credits |
| What businesses buy, by type of asset | `data_files/business_investment/`, by `scripts/build_business_investment.py` | CBO's investment model on GitHub, once a year. A projection that has no newer purchases grows from the last year on file |
| CBO's budget options | `spending_options.py`, `data_files/validation/cbo_options_2027/`, the two lists in `assistant/benchmarks.py` | Every second December |
| The share of earnings below the Social Security cap | `SHARE_BELOW_MAXIMUM` in `scripts/build_projections_by_date.py` | CBO's long-term economic projections, in the same repository (`long_term_economic/rates_<month>.csv`). They came out in March in 2024 and 2025, after the projection, and with it in 2026. Until the new file is there, name the last one, and change it when the new one comes out |
| How the economy responds, for the view with economic feedback | `data_files/economic_feedback/published_responses.csv`, by hand, with the page of each number | CBO's working papers on its methods, and its rules of thumb, which came out in April in 2026. The interest rate on added debt comes from its budget file, by `scripts/build_feedback_inputs.py` |
| Wages by size, for the Social Security cap | `data_files/payroll/ssa_net_compensation.csv` | The Social Security Administration, each autumn |
| What Social Security paid in the years before the projection's table begins | `BENEFITS_PAID` in `microsim/families_by_year.py`, by hand. It ends with 2025, so it serves a table that begins with 2026. A test in `tests/test_incomes_by_kind.py` fails when a year is missing | CBO's Historical Budget Data, with each projection |
| Federal debt at the start | `initial_debt_gdp` in `models/olg/parameters.py` | With the projection, by hand: run the calibration again and reread `/generations` |
| The budget page | `scripts/build_budget_anatomy.py` | With the projection, through its own pinned files |
| Imports, their growth and the size of buyers' response | `scripts/build_tariff_tables.py`, from a pinned commit | CBO's tariff model on GitHub. Imports grow as CBO projected in January 2025 |
| The number of children and of adults, for the child credits and the household file | `scripts/fetch_cbo_population.py`, from a pinned commit | CBO's population projection, each January |
| The tariffs in force | `data_files/trade/tariffs_in_force.csv` | By hand, from each proclamation. A change moves the five live tariff pages |

Three constants are typed to an old edition on purpose: `CALIBRATION_RECEIPTS_VINTAGE`
(the corporate factor was set on it), `CAP_INDEXATION_VINTAGE` (one comparison uses it)
and `_EXPIRED_RATES_VINTAGE` (the last edition that shows the rates as expiring).

## Before the day

```bash
python scripts/rehearse_new_edition.py            # about two minutes
python scripts/rehearse_new_edition.py --tests    # and the test suite, about seven
```

The rehearsal copies the last commit, adds a made-up projection a year later than the
live one, switches the copy to it and exports the site's data. Run it on a commit that
includes the export, or the branch's own changes show up as moved comparisons. It prints
what the export could not work out and left off a page (nothing should be), which proposals
move, whether a comparison moves (none should), which texts still name the old projection
or its years, and which tests fail.

On 2 January 2027, 73 of the 75 proposals moved, no comparison did, and 68 of 8,611 tests
failed. Four of those compare the made-up tables with the lists in the scripts that copy
CBO's files. The other 64 name the texts and figures to bring up to date (step 8). A test
that is on neither list has found a fault, or it holds a figure without naming the
projection. Run the rehearsal again in the weeks before CBO publishes, and after any change
to how a module reads CBO's tables.

An amount that is typed for one year has to stay with that year when a page's ten years move on. The
second rehearsal found two pages that would have begun again from the same amount
([plan](../planning/lanes/REVIEW_rehearsal_january.md)). Both are worked out or copied year by year
now, and no page has such an amount. `tests/test_cbo_edition.py` fails when one gets it back.

With `--keep FOLDER` the copy stays, so the website can be built on the made-up projection:

```bash
python scripts/rehearse_new_edition.py --keep ../rehearsal
cd ../rehearsal/web && npm ci && npm run build && npm test
cd - && git worktree remove --force ../rehearsal
```

On the same day the website built there, `npm run layout` found nothing wrong, and 37 of its
707 tests failed. 36 of them type a figure, a year or a label from the pages. The other one
lays a proposal over the budget page, whose own file still had the old years. Read each one.
In December a test there had found a real fault, mended since: the split of a tariff by country
did not add up to its score.

A test that holds a figure worked out on one projection has to name that projection:
use the `february_2026` fixture in `tests/conftest.py`, or `on_edition()`. Build the page
with `start_year=2026` as well, because the site's first year moves with the projection.
`tests/test_cbo_edition.py` fails when a module names the live edition instead of asking
for it, and when a cached answer doesn't say which edition it belongs to.

## On the day

**1. If the tables have to wait,** add CBO's publication date to
`_UNBUNDLED_CBO_RELEASES` in `fiscal_model/data/freshness.py`. The data status then says
that a newer projection exists, and `python scripts/check_readiness.py --strict` stops
passing until the switch. The tables come from
[CBO's data repository](https://github.com/US-CBO/cbo-data). CBO may publish the report
before the files are there. Its website has the same tables as spreadsheets, but it
refuses scripts, so somebody has to download them in a browser.

**2. Note the last snapshot on the old projection.** Run
`python scripts/site_snapshots.py --verify` and write the last id into the plan, so that
older citations have an end point. [`DATA_RELEASES.md`](DATA_RELEASES.md) has the steps
for a release with a DOI, if one is wanted.

**3. Write the plan before looking at a new score.** One file in `planning/lanes/`,
committed first: what CBO changed and why, which proposals should move, in which
direction and by about how much. No comparison should move, and no limit in
`.github/workflows/validation-dashboard.yml` should change.

**4. Copy the tables.** Each script reads CBO's files at a pinned commit and checks their
SHA-256. Set the commit and the digests, add the edition to the script's `VINTAGES`, and
run it. The last one names its one file, and the table it writes, at the top.

| Script | Tables | Check |
|---|---|---|
| `fetch_cbo_baseline.py --save-sources` | budget and economy | `--offline-check` |
| `fetch_cbo_tax_parameters.py` | brackets, credits and other tax rules | `--check` |
| `fetch_cbo_income_detail.py` | incomes and taxes by calendar year | `--offline-check` |
| `fetch_cbo_revenue_detail.py` | receipts by source | `--offline-check` |
| `build_projections_by_date.py` | wages, and the share of earnings below the Social Security cap, for the Social Security pages and a payroll tax typed into Ask | `--check` |
| `build_feedback_inputs.py` | people at work and in the labor force, for the view with economic feedback. Its months are in `PROJECTIONS` | `--check` |
| `fetch_irs_outlays.py` | the IRS's budget by account | `--check` |

Compare the ten-year deficit with the one CBO prints before going on. In 2026 CBO posted
a corrected report about six weeks after the first one, so look again later.

**5. Switch.** Add the edition to `EDITIONS` in `fiscal_model/edition.py` with its
date, its first year and its citation. Change `LIVE_EDITION`. Add the member to
`BaselineVintage` in `fiscal_model/baseline.py`. Take the date out of
`_UNBUNDLED_CBO_RELEASES`. Then run `tests/test_cbo_edition.py`. It fails when a table
lacks one of the ten years, or a line that the last projection had. The budget table
counts an absent line as zero, so find out what became of it before going on: CBO may
have renamed it.

**6. Check the law.** CBO's report says which laws and which tariffs its projection
assumes. Read these against it, and change the date beside each one checked:

- the status of each proposal in `fiscal_model/policy_status.py`;
- the summary of current law in `fiscal_model/current_law_view.py`;
- the note on tariffs in `web/lib/lawStatus.ts`, which prints on the February 2026
  projection only;
- the tariffs in force in `tariffs_in_force.csv`, and the sentences on the five live
  tariff pages that say what the February 2026 projection still counts;
- `TARIFFS_IN_FORCE` in `policy_status.py`. Those five pages say they start from the
  tariffs in force in December 2026 because the February 2026 projection holds older
  ones. Once CBO's own projection holds the same tariffs, they need no such words;
- the part on tariffs in `docs/METHODOLOGY.md` and in Ask's
  `tariff_scoring_methodology.md`.

**7. Export and compare.**

```bash
python scripts/build_current_evidence.py
python scripts/export_static.py
python scripts/site_snapshots.py --verify
python scripts/rehearse_new_edition.py --compare OLD/site_data site_data
```

`OLD` is a copy of the site's data from before the switch. Read every proposal that
moved against the plan. One that moved in a direction the plan did not expect is a
question to answer before going on.

**8. Bring the labels and texts up to date.** Run the test suite, and `npm test` in `web/`.
What fails now is text and typed figures that quote the old projection:

- the worked answers in `classroom/assignments/` (21 tests in January's rehearsal);
- Ask's notes in `fiscal_model/assistant/knowledge/` (12 tests), above all
  `cbo_baseline_2026.md`, which needs a successor;
- sentences on the pages that quote a score made here (10 tests), in
  `public_limitations.py` and `closest_published.py` (`fiscal_model/validation/`);
- the tables and examples in README, `docs/METHODOLOGY.md`, `docs/ARCHITECTURE.md` and
  `docs/VALIDATION.md` (14 tests), and the example links with `baseline=february2026`;
- the methods page of the older app (`tests/test_older_methods_page.py`);
- how far apart two income thresholds may be before Ask stops calling them alike
  (`SAME_LEVEL_FACTOR` in `assistant/benchmarks.py`);
- the ten-year total that `tests/test_baseline_export.py` types from CBO's table;
- the who-pays labels behind Build's starting packages, if
  `tests/test_policy_tags_current.py` fails: run `python scripts/derive_policy_tags.py`.
  Read the five packages beside their cards either way, because the scores choose them too.

Then read the two lists that the comparison in step 7 printed. The first has the texts that
name the old projection or its ten years. Some of them are about it, such as the notes on the
Supreme Court's ruling of February 2026. The second has the sentences on the proposals' pages
that give only the first or the last of the old ten years. Most of those are about a law or a
published figure and stay. Any that describes this site's own years is wrong now. The
Changes page writes its own reason beside each score that moved with the projection.

**9. Finish as with any change that moves scores:** the checks in
[`CLAUDE.md`](../CLAUDE.md), an entry in [`CHANGELOG.md`](CHANGELOG.md) with the last old
snapshot and the first new one, and the outturn in the plan. Then look at the site on the
new export at phone width too, because the first and last year change in every chart.

## What this can't do

- The rehearsal makes its tables from the ones on file. A change in the layout of CBO's
  own files shows only on the day.
- It can't serve two projections side by side. The switch is one value for the whole
  site.
- The household file has a fixed number of families. On the projection of February 2026 it
  has room for 8.4% more tax returns than CBO expects for 2026 and for 7.5% more in 2036.
  CBO's last three projections differ by 2.5% at most. If a new one needs more families than
  there are, `microsim/families_by_year.py` stops and says so.
- A frozen Build link is not locked on the website (`web/components/PackageBuilder.tsx`
  doesn't use `web/lib/frozen.ts`). The older app locks it.
- The table of snapshots on `/data` doesn't show which projection each one used. The
  snapshot's own file does.
- A classroom exercise has no field for the projection its worked answers use.
