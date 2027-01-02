# CLAUDE.md

Rules and commands for AI sessions in this repository. Results belong in the plan of their piece of work
(`planning/lanes/`) and in `docs/CHANGELOG.md`. `tests/test_instruction_file.py` keeps this file short
and its paths true.

## The project

The Fiscal Policy Calculator estimates what a tax or spending proposal does to the federal budget,
to households and to the economy, and shows how its estimates compare with published ones.

- **The live site** is https://fiscal.lwilsesamson.com. `web/` is a Next.js site that reads the
  static export in `site_data/`. `engine/` is the scoring API beside it. It holds only what
  `engine/build.py` copies, so a file that the API or Ask reads at run time has to be on that list
  (`tests/test_engine_bundle.py`). A merge to `main` puts both live within minutes.
- **The calculator** is the Python package `fiscal_model/`. `api.py` serves it, and
  `scripts/export_static.py` writes `site_data/` from it. Every night at 06:00 UTC a job
  (`.github/workflows/update-bills.yml`) reads the tracked bills' statuses, exports again and
  commits to `main`.
- **The first version**, a Streamlit app (`app.py`, `app_pages/`, `components/`,
  `fiscal_model/ui/`, `classroom_app.py`), still runs behind a "moved" banner. It gets no new
  features, but what it says has to stay true and its tests have to pass. Running it rewrites
  `fiscal_model/data_files/bills.db`: restore it.
- **What comes next** is only in `planning/ROADMAP.md`.

## Commands

```bash
pip install -r requirements.txt

# Python tests, about 8,400. Leave ANTHROPIC_API_KEY unset, as CI does: some would call the API.
ANTHROPIC_API_KEY= python -m pytest tests/ -q -n 4
ANTHROPIC_API_KEY= python -m pytest -m e2e tests/e2e -q  # the older app in a browser

# Lint, and the blocking type check. CI also runs it on Python 3.10, where NumPy's types are
# narrower: annotate an array variable that is assigned twice.
ruff check bill_tracker classroom engine fiscal_model scripts tests app.py api.py app_pages components classroom_app.py
mypy $(grep -v '^#' mypy.gate.txt | grep -v '^[[:space:]]*$')

# The website, from web/. `npm run layout` needs the built site running (npm start) and opens every
# kind of page at two widths.
npm ci && npm test && npm run typecheck && npm run build

# The accuracy limits, as in .github/workflows/validation-dashboard.yml
python scripts/cold_holdout.py --max-mean-error 10 --min-within-25pct 48
python scripts/cold_holdout.py --max-class-mean-error \
  agi_inclusive_surtax=15 ordinary_rate_change=7 capital_gains=24 corporate=11 \
  enacted_law_spending=6 discretionary_spending=6 payroll=7 tax_expenditure=18 \
  carbon_tax=9
python scripts/run_loo.py --donor-matrix --max-mean-error 75

# Every comparison, the "Who pays" checks, the release check
python scripts/run_validation_dashboard.py
python scripts/distribution_tests.py
python scripts/check_readiness.py --strict

# Made by scripts, never by hand
python scripts/build_validation_headline.py  # the count in the footer; run it before the next one
python scripts/build_current_evidence.py     # the accuracy figures, here and in the documents
python scripts/derive_policy_tags.py         # the who-pays labels that pick Build's packages
python scripts/export_static.py              # site_data/
python scripts/site_snapshots.py --verify    # the chain of dated records inside it

# Score one proposal
python -c "from fiscal_model import FiscalPolicyScorer, TaxPolicy, PolicyType; s = FiscalPolicyScorer(); print(s.score_policy(TaxPolicy(name='test', description='+1pp at 400K', policy_type=PolicyType.INCOME_TAX, rate_change=0.01, affected_income_threshold=400000)))"
```

## How a change is made

One pull request per piece of work, from `main`. The owner merges, or says "merge" for that pull
request. Merge `main` into a branch that has been pushed, and never rebase it.

1. **Plan first when a score can move.** Commit `planning/lanes/<NAME>.md` before computing
   anything: what is wrong, the method, the sources, and the range you expect for every page and
   comparison that can move. If the method changes later, add a dated section and commit it before
   the new run. The last commit adds the outcome, misses included. A finished plan is a record and
   is not rewritten.
2. **Never tune.** No rate, response or amount is set to reach a published score. A result that got
   worse is reported as worse. An input without a source is called an assumption, on the page and in
   `docs/METHODOLOGY.md`.
3. **Open the source.** Before a figure goes in, open the document that prints it. Check the years,
   the version, whether it is gross or net, what it covers, and whether a newer estimate exists.
   Compare ten-year figures on the same years, or say that they differ.
4. **Log a correction.** An error that was live gets an entry in
   `fiscal_model/data_files/errata.json` that quotes the wrong line and links the fix. Never reword
   a line that an entry quotes from a plan or a code comment.
5. **Say what moved.** Put an entry at the top of `docs/CHANGELOG.md`. A page whose score moves
   needs its reason in `web/lib/changes.ts`, under `"<export date>:<preset id>"`.
6. **Read every text that describes the thing you changed**, on the site, in the documents and in
   Ask's notes, and look at the pages at phone width before you push.
7. **Export last, as its own commit.** Commit code and text, run the export, verify the snapshots,
   then commit `site_data/`. If two branches both export, or the nightly job has run since: merge
   `main`, take out your own unmerged snapshot, take `main`'s `site_data/`, and export again. Never
   delete a snapshot that is on `main`.
8. **Run what CI runs** before the push. A limit on accuracy is never loosened without the owner,
   and no test is skipped to get a green check.

## What may be said about accuracy

The calculator is compared with published figures in three ways that answer different questions.

- **Option checks** (`out_of_sample`) show prediction. Each option, proposal or law was written down
  with its source before the first score.
- **Real-policy checks** (`reconstruction`) set a score worked out from data or published inputs
  beside a score of the same policy.
- **Tuned to match** (`fitted`) shows nothing about accuracy. The amount is a published one, or was
  set from an existing figure.

Never average the kinds together, and never let one stand for another. Quote an average with its
count, and never write "validated within X%". When an average moves because rows joined, left or got
another target, say so beside it. No row is removed to go green. Blind tests (`sealed`) may be
recorded and described and are never used to fix the model, and on a page "out-of-sample" means them
alone.

These are today's figures. A script writes them here, in the README and in `docs/VALIDATION.md`,
where it also writes every comparison (`scripts/validation_tables.py`).

<!-- accuracy figures: written by scripts/build_current_evidence.py, not by hand -->
| Kind of check (its name in the code) | Comparisons | Average gap | Median gap | Within 15% | Within 25% |
|---|--:|--:|--:|--:|--:|
| Option checks (`out_of_sample`) | 54 | 8.7% | 5.8% | 47 | 49 |
| Real-policy checks (`reconstruction`) | 79 | 26.3% | 15.6% | 37 | 50 |
| Tuned to match (`fitted`) | 8 | 10.9% | 0.2% | 6 | 6 |

- **Comparisons that left the real-policy checks.** With the 3 withdrawn ones put back at the gap they had, the average is 35.2% over 82. Another 3 stopped being tests, because their amount turned out to be a published one or one set from an existing figure. With those put back instead, it is 26.4% over 82.
- **Gaps above 100%.** 3 of the 79 real-policy checks miss by more than their whole figure: `pwbm_39_with_stepup` (235.9%), `jct2024_buyback_tax_4pct` (115.6%), `pwbm_39_no_stepup` (115.0%). Without them the average is 21.2%.
- **Published figures.** Of the 141 comparisons that count, 135 use a figure that a document prints for the policy. Over those alone, the real-policy checks average 26.2% (76 of them) and the tuned ones 16.5% (5).
- **One amount left out at a time.** Worked out again without their own figure, 18 policies come out 43.0% off on average. Only 3 of them had a typed-in amount to take away, and those average 68.2%.
- **"Who pays".** Against nine published tables, the average gap is 0.5 share points for the 2017 law's rates, 1.4 for its child credit, 2.6 for the 2021 payments and credits, 3.9 for ending the SALT cap, 0.7 for ending the SALT deduction, 0.7 for ending the one for mortgage interest, 0.9 for ending the one for gifts, 0.7 for today's payroll taxes, and 3.4 for a higher Social Security maximum.

| Option checks, by kind of policy | Comparisons | Average gap | Largest gap |
|---|--:|--:|--:|
| Capital gains changes | 7 | 18.6% | 43.9% |
| Changes to deductions and exclusions | 4 | 14.7% | 33.8% |
| Income surtaxes | 5 | 11.5% | 42.5% |
| Corporate rate changes | 4 | 8.7% | 13.4% |
| Carbon taxes | 7 | 7.2% | 13.2% |
| Income tax rate changes | 11 | 5.6% | 27.5% |
| Payroll tax changes | 8 | 5.0% | 6.6% |
| Discretionary spending changes | 5 | 4.6% | 10.8% |
| Spending laws | 3 | 4.2% | 9.8% |
<!-- end of the accuracy figures -->

## Rules that came out of past errors

Each has its reasons in the plan named after it, in `planning/lanes/`.

**CBO's projection** (`REVIEW_new_cbo_edition.md`)
- `LIVE_EDITION` in `fiscal_model/edition.py` says which projection the site runs on. Modules ask
  `current_edition()` and never name one. A function that keeps its answer keys it by edition.
- A comparison runs on `COMPARISON_EDITION`, or on the older projection its row names, and does not
  move when the switch does. A test that holds a figure names its projection (the `february_2026`
  fixture, or `on_edition()`).
- On the day CBO publishes, follow `docs/BASELINE_ROLLOVER.md`. The tables come from
  `US-CBO/cbo-data` on GitHub, pinned by commit and SHA-256, because cbo.gov refuses scripts.

**Comparisons** (`REVIEW_older_figures.md`, `REVIEW_source_labels.md`, `REVIEW_comparison_years.md`,
`REVIEW_older_projections.md`)
- A row is a test only when its amount is worked out from data or published inputs. A copied amount
  sets `carried_from_published`. An amount chosen to reach a figure makes the row fitted, and a new
  target does not undo that.
- A figure is published only if a document prints it for that policy. A row without one needs an
  entry in `validation/closest_published.py`. Write "I found no score of this", never "nobody has
  scored it".
- A target moves through `validation/target_revisions.py`: registered in one commit, first scored in
  the next. A row is withdrawn for want of a document, or because another row makes the same check,
  and never for its error. The ids in `validation/holdout.py` keep their targets.
- A row runs on the ten years of its figure, and its record names them
  (`tests/test_comparison_years.py`). An option from before 2024 takes the wages, incomes, gains and
  prices CBO projected when it was priced (`projections_by_date.py`). The rest can still differ: check
  before you write that two are on the same terms. If a figure covers a slightly different policy, fill
  in `scope_differs`. Every place that shows the gap then says so.
- A design with no rate change gets no error band until three such designs in its class are tested.

**Taxes on people**
- A change of the ordinary rates rests on the income that CBO projects for each tax bracket
  (`rate_base.py`). Returns only say how a bracket's income is spread and who is in the top one. A
  typed threshold is in 2023 dollars and rises with incomes (`REVIEW_income_above_threshold.md`).
- Surtaxes, gains and the returns behind the deductions take a year's incomes from `income_classes.py`:
  CBO's number of returns, amount of each kind and shares of the top 1% to 50%, spread over the IRS's
  classes of 2023 (`REVIEW_incomes_of_each_year.md`). Only the first year in a file of CBO's is counted.
  A class is split by people and by dollars above the threshold (`REVIEW_income_class_split.md`).
- Unsold gains grow with household wealth (`REVIEW_gains_on_cbo_path.md`). The lasting response of gains
  is the Treasury's, the extra one of the first year an assumption, and the owner fixed both sizes
  (`REVIEW_gains_response_source.md`). A comparison leaves out early sales only where its document rules
  them out (`EARLY_SALES_RULE`).
- In a surtax on all income (`surtax.py`) gains respond as to their own rates and other income as on the
  rate pages. Its threshold moves as its source says (`REVIEW_congress_surtax.md`).
- A cut that reaches low and middle incomes starts from all of today's law, with the credits paid out and the
  deductions beside the standard one (`additional_deductions.py`, `REVIEW_congress_exemption.md`).
- A bill that cuts some taxes and raises others can hide errors that cancel. Its page sets each part
  beside every organization that prints one (`data_files/validation/bill_parts.csv`), and the sign of
  the response is checked on the part that responds (`REVIEW_congress_keep_your_pay.md`).
- A behavioral response has the sign of the change it shrinks, except where a source says otherwise
  (`SWEEP_offset_sign.md`, `tests/test_offset_sign_contract.py`).
- Household credits, the estate tax and the AMT are scored against today's law. What CBO projects a tax
  to collect is an input. A copied score of the same policy is not (`REVIEW_todays_law.md`).
- The household file has every family. Refundable credits and "Who pays" need the ones that file nothing
  (`load_default_population`), a comparison with IRS tables the filed returns alone
  (`load_filed_returns`). `microsim/data_builder.py` makes the file (`REVIEW_household_file.md`).
- In each class of income the file has the IRS's amount of each kind of income, and its numbers of returns
  with a child credit and of workers without children who get the earned income credit. From $1 million
  up its records are made up. What the IRS paid out sets no weight and is averaged with nothing
  (`validation/household_checks.py`; `REVIEW_income_mix.md`, `REVIEW_children_on_returns.md`,
  `REVIEW_workers_without_children.md`).
- Who has a Social Security number comes from `microsim/work_numbers.py`, where a share of 64% is an
  assumption. Each law and bill has its own rule on it for the child credit: read the bill. The
  Treasury's rule of December 23, 2026 on refunds stays out until the courts have ruled
  (`REVIEW_who_can_claim.md`).
- The 2017 law is worked out on tax returns under two laws, part by part in CBO's order, and comes out
  15% under CBO's estimate. No input closes that gap. The 2025 law's lines use the order in which the
  Joint Committee counted them, not its table's (`REVIEW_law_of_2017_from_returns.md`). The
  archived minimum tax page prices the relief alone and stays at half of CBO's figure
  (`REVIEW_minimum_tax_inside_law.md`).
- Each SALT score names its own document's law, incomes and years, and adds no response, because CBO
  describes one without giving its size (`REVIEW_salt_method.md`).
- Two rules on gifts began in 2026: a floor of 0.5% of income for itemizers, and up to $1,000 for
  others. How unequal gifts are is an assumption. A limit on gifts counts each dollar for itself
  (`REVIEW_gift_limit.md`). The SALT and mortgage deductions cost a fifth to a quarter less here than on
  official lists. Set no input by it (`REVIEW_gift_rules.md`).
- The deductions that end after 2028 rest on the Treasury's claims of 2025 in three income bands. In a
  band tips and overtime go by each earner's pay (`REVIEW_who_claims_tips_and_overtime.md`). The one for
  older people costs a fifth more than CBO says (`REVIEW_temporary_deductions.md`).

**Taxes on companies and payrolls, tariffs, drugs, the IRS**
- Corporate rate changes follow CBO's receipts. The credit factor is not reset to a newer estimate,
  because the pages are compared with it (`REVIEW_corporate_receipts.md`).
- `data_files/trade/tariffs_in_force.csv` is kept by hand, with a source for every line. A tariff
  that ends or changes moves five live pages and their comparisons, so it gets its own pull request.
  One without a public list of goods is left out and named (`REVIEW_tariffs_in_force.md`).
- A deduction for equipment is worth what the Joint Committee's lists of tax breaks say. The result
  for the 2025 law is a third above that committee's score, and no factor closes the gap
  (`REVIEW_congress_bonus_depreciation.md`).
- Published scores of a 4% buyback tax are a factor of three apart. The method was fixed first
  (`REVIEW_congress_buyback_tax.md`).
- The carbon tax follows CBO's model on EIA's emissions and prices (`scripts/build_energy_inputs.py`).
  When it arrives follows two taxes on coal, not CBO (`REVIEW_carbon_tax_arrival.md`).
- Clean-energy credits cost what the Treasury's list says (`REVIEW_clean_energy_credits.md`), and the
  company minimum tax brings what the IRS counted for 2023 (`REVIEW_last_typed_amounts.md`).
- What is already law is not a saving (`REVIEW_drug_pages_todays_law.md`).
- IRS money is compared only with figures after its cost (`REVIEW_irs_funding.md`).
- What a payroll tax costs in other taxes depends on whose pay it is taken from (`payroll_offset.py`).
  A comparison takes the side its page names. That pay moves into untaxed benefits at 0.25 is an
  assumption (`REVIEW_payroll_offset.md`).
- The pay above the Social Security maximum is CBO's share of covered earnings. Social Security's wage
  table only spreads it over higher levels. CBO takes a growing part off the tax and does not say why, so
  do not close the gap with the response (`REVIEW_pay_above_maximum.md`).
- Tax above the Social Security maximum is paid late in the year and tax below it early
  (`payroll.arrival_between`). CBO's first years are lower still, and no delay is added
  (`REVIEW_payroll_arrival.md`).

**"Who pays" and the economy**
- A split has a published table with its address in `data_files/distribution/`, or comes from the
  household calculation. One without a source is not shown. The table adds up to the page's score in
  one year (`REVIEW_distribution_sources.md`, `REVIEW_who_pays_tables.md`).
- The household tables, the change in work, the second estimate and Build's overlaps take a year's
  families from `microsim/families_by_year.py` and its law from `microsim/year_law.py`. The families have
  CBO's numbers and the incomes of the returns behind the scores. The credits' scores take them too
  (`REVIEW_families_in_credit_scores.md`). A table older than 2023 is compared on 2023. No input is set to
  come closer to a published table (`REVIEW_families_of_each_year.md`).
- A payroll tax table goes by each person's pay (`pay_by_income.py`). For these tables alone the household
  file is weighted to the IRS's wages, self-employment tax and extra Medicare tax by class of income. The
  tables of Penn Wharton and the Treasury are checks and set nothing (`REVIEW_who_pays_payroll.md`).
- Every surface takes the view with economic feedback from `dynamic_view.run_dynamic_view`.
- The responses in that view are ones CBO printed, each with its page in `data_files/economic_feedback/`.
  CBO's own estimates for three laws stand beside it (`validation/feedback_checks.py`) and set no number
  in it. A page that can't work out how much people would work counts no change and says so
  (`REVIEW_economic_feedback.md`).
- In the generational model a payroll tax rate changes nothing by itself, so the page has no control
  for it (`REVIEW_generational_model.md`).

**Build, archived pages, the tracker**
- A starting package's card may promise that something stays out only if a commitment under
  `protected` in `composer/archetypes.yaml` rules it out (`REVIEW_starting_packages.md`).
- `pre_2025_law=True` in `policy_status.py` archives a page. It then needs an answer in
  `current_law_view.py` and a pointer to the page that replaced it.
- Preset ids never change, because links use them. Labels may.
- An amount on the Bill tracker comes only from `bill_tracker/cbo_estimates_read.csv`, after opening
  CBO's document. Take CBO's newest estimate, copy the version, years and date, and never match a
  bill by its title (`REVIEW_bill_tracker_amounts.md`).

**Records only the owner can sign**
- In `data_files/published_estimates/` only the owner marks a figure as checked. New ones go in as
  `pending_check` and stay off the site (`docs/PROVENANCE_POLICY.md`).
- A note on a gap in `data_files/validation/miss_explanations.yaml` starts as a draft. Merging a pull
  request that quotes it in full approves it.

**Ask**
- It leads with the calculator's own figure and declines what no module can price. The scores beside
  it come from the short lists in `assistant/benchmarks.py`, all on today's law, and never from
  `KNOWN_SCORES`.
- The daily and monthly cost caps are checked before every request, a turn makes at most four
  rounds of tool calls, and a citation without a source is taken out. On Vercel, Ask refuses every
  paid call unless the shared store is set (`assistant/shared_ledger.py`). Settings
  are in `assistant/rate_limit.py`, the rules for a note in `assistant/knowledge/README.md`.

**Traps**
- A new field on the `Policy` base class changes the hash in every shared link. A method does not.
- A FastAPI response model drops a field it does not list. Add a field to `api.py` and to
  `web/lib/types.ts` as well.
- "Nothing moved" is evidence only if the check would have noticed. A sweep has to fail on a row it
  could not score.

## Writing

`docs/STYLE_SHEET.md` has the rules. In short: plain full sentences, US spelling, no em dashes, no
marketing words. The site speaks as "I". Plus adds to the deficit and minus reduces it. Pages and
documents never type an accuracy figure that a script can supply.

## Where things are

Paths are under `fiscal_model/` unless they start with another folder.

| Topic | Files |
|---|---|
| Scoring | `scoring.py` (`FiscalPolicyScorer`), `scoring_engine.py`, `policies.py`, `policies_core.py`, `behavioral_weight.py`, `parameter_registry.py` |
| Proposals | `app_data.py` (the presets), `preset_ids.py`, `policy_status.py`, `current_law_view.py`, `preset_handler.py` |
| CBO's projection | `edition.py`, `projections_by_date.py`, `baseline.py`, `cbo_baseline_data.py`, `cbo_income_detail.py`, `cbo_revenue_detail.py`, `cbo_tax_parameters.py` |
| Income taxes | `rate_base.py`, `surtax.py`, `income_classes.py`, `tax_exemption.py`, `standard_deduction.py`, `keep_your_pay.py`, `additional_deductions.py`, `tcja.py`, `law_of_2017.py`, `amt.py`, `salt_itemizers.py`, `mortgage_interest.py`, `charitable_gifts.py`, `itemized_deductions.py`, `tax_expenditures_core.py`, `temporary_deductions.py`, `data/irs_soi.py`, `data/capital_gains.py` |
| Credits, health, drugs | `credits_core.py`, `credits_current_law.py`, `monthly_child_credit.py`, `cbo_population.py`, `ptc.py`, `employer_health_limit.py`, `pharma.py` |
| Companies and trade | `corporate.py`, `bonus_depreciation.py`, `buyback_tax.py`, `company_minimum_tax.py`, `foreign_income.py` (before 2026: `international.py`), `trade.py`, `tariff_model.py`, `carbon_tax.py`, `climate.py` |
| Payroll, estates, the IRS | `payroll.py`, `payroll_offset.py`, `social_security/`, `estate.py`, `estate_receipts.py`, `enforcement.py` |
| Spending | `spending_options.py`, `spending_outlays.py` |
| Households | `microsim/` (mainly `microsim/population.py`, `microsim/income_mix.py`, `microsim/families_by_year.py` and `microsim/year_law.py`), `data/cps_asec.py`, `pay_by_income.py`, `distribution.py`, `distribution_laws.py`, `distribution_table.py`, `published_distributions.py` |
| Economy | `dynamic_view.py`, `economic_feedback.py`, `household_response.py`, `supply_channel.py`, `models/macro_adapter.py`, `models/olg/` |
| Comparisons | `validation/scorecard.py`, `cbo_scores.py`, `cbo_options.py`, `preregistered.py`, `scenarios.py`, `benchmark_sources.py`, `credibility.py`, `public_limitations.py`, `loo.py`, `sealed.py`, `law_of_2025_lines.py`, `household_checks.py` there |
| Packages | `composer/`, `package_interactions.py` |
| Ask | `assistant/` |
| Export | `scripts/export_static.py`, `scripts/site_snapshots.py`, `result_views.py`, `derivation.py` |
| The website | `web/app/` (pages), `web/components/`, `web/lib/` (what a page works out, each with a test beside it) |
| Texts kept as data | `data_files/glossary.yaml`, `methods_modules.yaml`, `errata.json`, `validation/miss_explanations.yaml` there |

`docs/ARCHITECTURE.md` has the design and `docs/METHODOLOGY.md` the methods, the parameters and
their sources, all as of today: what a change replaces is in its plan
(`tests/test_methods_document.py`). `docs/VALIDATION.md` lists every comparison and its rules. Their
history is in `planning/METHODOLOGY_RECORD.md` and `planning/VALIDATION_RECORD.md`.
