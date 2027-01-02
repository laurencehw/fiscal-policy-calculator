# Fiscal Policy Impact Calculator

[![Tests](https://github.com/laurencehw/fiscal-policy-calculator/actions/workflows/tests.yml/badge.svg)](https://github.com/laurencehw/fiscal-policy-calculator/actions/workflows/tests.yml)
[![Coverage Gate](https://img.shields.io/badge/coverage_gate-85%25-brightgreen)](https://github.com/laurencehw/fiscal-policy-calculator/actions/workflows/tests.yml)
![Python 3.10-3.13](https://img.shields.io/badge/Python-3.10--3.13-blue)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An open, benchmark-audited workbench for U.S. budget scoring: the arithmetic behind each ten-year estimate, beside the published scores it is checked against.

**[Launch the app](https://fiscal.lwilsesamson.com)** (the original Streamlit version is still at [fiscal-policy-calculator.streamlit.app](https://fiscal-policy-calculator.streamlit.app) but is no longer updated)

---

## What it does

The calculator scores fiscal policy proposals through a three-stage pipeline:

1. **Static scoring** — Direct revenue effect of rate/policy changes, from CBO's projections of incomes and IRS Statistics of Income data
2. **Behavioral adjustment** — Taxpayer response via the Elasticity of Taxable Income (ETI = 0.25, [Saez et al. 2012](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf))
3. **Economic feedback** *(optional)* — What the proposal does to output, jobs and interest rates, and what that does to the budget, with responses that CBO has published

### 77 pre-built proposals across 13 policy areas, plus an illustrative group

| Category | Examples | Count |
|----------|----------|-------|
| TCJA / Individual | Full extension (+\$3.4T), rates only, no SALT cap | 4 |
| Income Tax | The Millionaires Surtax Act (-\$936B), the two parts of the Working Americans' Tax Cut Act (a tax cut of +\$1.52T and a surtax of -\$922B), the Keep Your Pay Act (+\$5.79T), 5-point surtax above \$1M, 3-point surtax above \$2M, top rate to 45%, 2-point Medicare surcharge on high earners, 2-point rate cut above \$50K, 5-point cut in every rate | 10 |
| Corporate | Rate raised to 28% (-\$900B), rate cut to 15% (+\$874B), end of the write-off of new equipment (-\$538B), 4% tax on stock buybacks (-\$145B) | 4 |
| International Tax | Foreign profits at the full rate (-\$292B), FDII export deduction ended, Pillar Two and Biden package (both archived) | 4 |
| Tax Credits | The American Family Act's monthly child credit (+\$1.48T), 2021 child credit restored (+\$615B), 2021 credit for workers without children (+\$157B) | 4 |
| Estate Tax | TCJA extension, \$3.5M exemption and 45% rate, full repeal | 3 |
| Payroll / SS | Donut hole, eliminate cap, 13.4% rate, chained-CPI COLA, retirement age 68, state and local coverage, NIIT on active owners (-\$300B) | 8 |
| AMT | Extend TCJA relief, repeal individual/corporate | 3 |
| ACA / Healthcare | Extend enhanced PTCs, repeal all PTCs | 2 |
| Tax Expenditures | SALT cap, an end to the SALT deduction (-\$301B) and to the one for mortgage interest (-\$301B), employer health limit (-\$604B), gains taxed at death (-\$320B), charitable, tips, overtime, senior and car-loan deductions after 2028 | 11 |
| IRS Enforcement | \$5B a year more for audits (-\$85B after its cost), the 2022 law's IRS money (archived) | 2 |
| Trade / Tariffs | End the tariffs added since January 2025 (+\$1.54T), only the July 2026 ones on 60 economies, only those on metals or on cars, two more points on all imports; five older tariffs (archived) | 10 |
| Climate / Energy | Carbon tax of \$50 a ton (-\$1.69T) or \$25 (-\$904B), an end to the clean-energy credits that are left (-\$274B), a smaller step for them (-\$119B); IRA clean-energy credit repeal, EV credit repeal and IRA credit extension (all archived) | 7 |
| *Illustrative figures* | Expanded drug negotiation, insulin cap for private insurance, international reference pricing, drug negotiation and insulin package, restoring IRS funding | 5 |

The last group comes after the other live groups on Explore and Build, under a note that calls its figures rough sketches and asks readers not to quote them as estimates. No constant is fitted to a published figure for any of them. Only two of the five have one: the insulin cap comes out at about a fifth of its figure, and the one for IRS funding is a rough range. Each proposal's page compares its score with the published figure, or says that none was found. Nothing was removed from any registry, so their share links and frozen assignment links still score. Plus fully custom policy design with adjustable parameters.

### Navigation and URLs

The live site is a Next.js app (`web/`), with the Python engine behind it. Its
navigation has three groups, and every page is addressable, so any view can be
linked, bookmarked, or pasted into a document:

| Group | Page | URL | What it does |
|-------|------|-----|--------------|
| | **Home** | `/` · `/?vs=<id>` | start page: one proposal against its published score |
| Policies | **Explore** | `/explore` · `/explore/<id>` | every preset proposal, scored beside the published score it is checked against |
| | **Compare** | `/compare?ids=<a,b,c>` | up to three proposals side by side, year by year |
| | **Build** | `/build?values=<archetype>` · `?policies=<ids>` · `?add=<id>` | a package from the checklist or from your values |
| | **Tailor** | `/tailor` | your own income, capital gains and dividends, or corporate rate change |
| Topics | **Social Security** | `/social-security` | SSA actuaries' reform options toward 75-year solvency |
| | **States** | `/states` | federal and state income tax together in the ten largest states |
| | **Generations** | `/generations` | the overlapping-generations model, by age cohort |
| | **Bill tracker** | `/tracker` | CBO's cost estimates for a checked list of bills, each read in CBO's own document |
| Learn | **Ask** | `/ask` | citation-grounded questions answered from these scores |
| | **Classroom** | `/classroom` | problem sets checked against the model |
| | **Methods** | `/methods` | how a policy is scored, and how far scores sit from published ones |
| | **About** | `/about` | who made this and how to read its numbers |
| Footer | **Data**, **What changed** | `/data` · `/changes` | the open data API and citations; what moved in the nightly exports |

The frozen Streamlit app (`app.py`) still uses the older verb-first layout
(Ask · Build · Tailor · Explore · More ▾) and the query-string links below.

Share links additionally stamp `baseline=<vintage>`, `spec=<policy hash>` and
`mode=conventional|dynamic`, so a link says which baseline and which run
produced its numbers. Older links — including the pre-redesign
`?analysis=preset&preset=<label>&run=1` form — are rewritten transparently.
Data Status and Model settings live in popovers in the shared page chrome; on
phones the top nav collapses into a sidebar toggle.

**Frozen assignment links (classroom).** Adding `&engine=<macro model>&frozen=1`
to those stamps turns them from a record of a past run into a lock on the next
one, so a class hands in one set of numbers rather than one per student:

```
/explore?preset=tcja-full-extension&dynamic=0&run=1
        &baseline=february2026&engine=cbo_responses&spec=506d91e321f8
        &mode=conventional&frozen=1
```

The baseline vintage, the macro model, dynamic scoring **and** the policy are
applied from the URL and their controls render disabled under "🔒 Frozen for
this assignment" — in the form, beside the Score button and in the ⚙ popover —
with a provenance line under the number. A link naming a baseline vintage this
deployment is not serving is **refused**: the page says which vintage the
assignment wants and scores nothing, rather than quietly answering with
different numbers. To make one, open a result surface with `?classroom=1`
(`/classroom` links there) and copy the **🔒 Assignment link** from Export
Results.

**Build** freezes the same way, over a *package* rather than one score:

```
/build?policies=ss-donut-250k,corporate-28pct&target=3.0&metric=pct_gdp
      &baseline=february2026&engine=cbo_responses&spec=424a0fef5bce
      &mode=conventional&frozen=1
```

The checklist, the deficit-target slider, the metric toggle and the search box
render disabled with the link's package ticked; `spec=` hashes the ids, the
target and the metric, so a hand-edited `policies=` is reported rather than
silently scored. The exports still work — a student has to be able to hand
something in. A `?values=<archetype>` or `?vector=` package can be frozen too,
because selection is deterministic: the model only ever translates free text
into values, and a link carries the values, never the text.

### Additional features

- **💬 Ask assistant** — Citation-grounded Q&A about public finance and this model's outputs. Streams answers from Claude Sonnet 4.6 with tool access to the app's scoring engine, CBO baseline, validation scorecard, and 22 notes written from CBO, JCT, Treasury, SSA, Penn Wharton, Yale Budget Lab, Tax Policy Center and other sources. Every substantive claim carries a `[^N]` footnote cross-referenced against the tool-call provenance; unsupported markers are auto-stripped. Hard daily cost cap ($5/day default across all visitors), per-session message cap, cool-down, and kill-switch protect the deployer's API budget. Available on the site's Ask page, in the older Streamlit app, and through a non-streaming `POST /ask` endpoint and an SSE `POST /ask/stream` endpoint.
- **Tariff scoring** — 10 presets, scored good by good and country by country with the method CBO published for its own tariff estimates ([`planning/lanes/REVIEW_tariffs_in_force.md`](planning/lanes/REVIEW_tariffs_in_force.md)). Five start from the tariffs in force on December 27, 2026: ending all of the ones added since January 2025, three parts of them, and CBO's option of two more points on all imports. Five older ones (universal 10%, China 60%, autos 25%, steel and aluminum 25%, reciprocal) start from the tariffs in place in **2024** and are archived. CBO's February 2026 baseline already counts tariffs imposed since then, so those five are not new revenue on top of today's tariffs. A score is net of the income and payroll taxes lost when a tariff lowers wages and profits, for which it uses the share JCT publishes for each year (24.7% in 2026, 24.1% in 2035). Foreign retaliation is left out of the score.
- **Behavioral offset sign check** — The scoring engine adds the behavioral offset to the static deficit effect, so an offset has to carry the same sign as the static revenue effect to shrink it. In September 2026 a sweep found 7 of 15 implementations that did not. `tests/test_offset_sign_contract.py` now checks every policy class. `TaxExpenditurePolicy` sets the direction reform by reform from published sources, because ending some tax breaks leads people to respond in ways that raise revenue.
- **State-level modeling** — Combined federal + state effective rates for top 10 states, with SALT cap interaction
- **OLG model** — 55 age groups in the style of Auerbach and Kotlikoff: what a capital tax, or a change in Social Security benefits, does to the economy in the long run and to each generation
- **Classroom Mode** — 9 assignments on the site's `/classroom` (intro → advanced), Laffer curve explorer, PDF export; the Streamlit version runs with `streamlit run classroom_app.py`
- **Bill Tracker** — CBO's estimates for a checked list of bills, each read in CBO's own document, beside the bill's last step from congress.gov
- **Shareable links** — Every proposal, custom change and package has its own address
- **Shareable Ask answers (older Streamlit app)** — Each assistant turn has a 🔗 Share button that generates a self-contained URL (gzip+base64 encoded payload, no backend state required) so recipients see the exact Q+A on open
- **Admin dashboard for Ask usage (older Streamlit app)** — Token-gated `💼 Admin` tab (URL `?admin=<token>` matching `ASSISTANT_ADMIN_TOKEN`) surfaces today's spend, 30-day cost/turn series, tool-usage frequency, cache-hit ratio, and recent-turns table read live from the `assistant_events` sqlite ledger
- **Evidence beside each result** — A result shows the published figure it is checked against, how far the calculator has missed on proposals of that kind, and the known limits

### How far to trust each part

| Part | What it covers | How it is checked |
|---|---|---|
| **The scoring core** | Ten-year scores with a behavioral response, the split by income ("Who pays"), and an optional view with economic feedback | Scores and splits are set beside published ones, below. The economic view uses responses that CBO has published. It is set beside CBO's own estimates for three laws and is far off in amount there, so it is a scenario |
| **Narrower parts** | The modules for single taxes and programs, the ten-state page, the generational model | Most modules work a score out from tax data and published inputs. A few repeat a published amount, and the proposal's page says so. The state page leaves out local taxes and state credits. The generational model gives the direction of an effect and a rough size, and [the methodology](docs/METHODOLOGY.md#overlapping-generations-model) shows how far its results move with each assumption |
| **Reading and teaching tools** | Ask, the Bill tracker, Classroom, share links | They show the calculator's figures and other people's, and make no estimates of their own. Ask cites its sources and has a daily cost limit |

### How close the estimates come

A score is set beside a published one wherever a document prints one for the policy. The comparisons come in three kinds that answer different questions, so they are never averaged together:

- **Option checks** ask whether the method predicts. Each is an option priced by CBO, a Treasury proposal or an enacted law that was written down, with its source, before the calculator first scored it. Nothing in the method was set to reach them, with one exception that `python scripts/cold_holdout.py` prints: the corporate credit factor was calibrated to two other houses' estimates.
- **Real-policy checks** set a score that is worked out from tax data or published inputs beside a published score of the same policy. A large gap there is a finding, and it stays on the page.
- **Tuned to match** rows test nothing. The calculator's amount is a published one, or was once set from an existing figure, so a small gap is expected.

<!-- accuracy figures: written by scripts/build_current_evidence.py, not by hand -->
| Kind of check (its name in the code) | Comparisons | Average gap | Median gap | Within 15% | Within 25% |
|---|--:|--:|--:|--:|--:|
| Option checks (`out_of_sample`) | 54 | 8.7% | 5.8% | 47 | 49 |
| Real-policy checks (`reconstruction`) | 79 | 26.4% | 15.6% | 37 | 49 |
| Tuned to match (`fitted`) | 8 | 10.9% | 0.2% | 6 | 6 |

- **Comparisons that left the real-policy checks.** With the 3 withdrawn ones put back at the gap they had, the average is 35.4% over 82. Another 3 stopped being tests, because their amount turned out to be a published one or one set from an existing figure. With those put back instead, it is 26.5% over 82.
- **Gaps above 100%.** 3 of the 79 real-policy checks miss by more than their whole figure: `pwbm_39_with_stepup` (235.9%), `jct2024_buyback_tax_4pct` (115.6%), `pwbm_39_no_stepup` (115.0%). Without them the average is 21.3%.
- **Published figures.** Of the 141 comparisons that count, 135 use a figure that a document prints for the policy. Over those alone, the real-policy checks average 26.4% (76 of them) and the tuned ones 16.5% (5).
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

There is no single accuracy figure for the calculator. The site's [Audit page](https://fiscal.lwilsesamson.com/audit) lists every comparison with both figures, the years each one covers, the source, and a note on what explains most gaps above 15%. [`docs/VALIDATION.md`](docs/VALIDATION.md) has the details, and `python scripts/run_validation_dashboard.py` and `python scripts/distribution_tests.py` print them all.

---

## Quick start

### Use the web app

Visit **[fiscal.lwilsesamson.com](https://fiscal.lwilsesamson.com)** — no installation needed. The site is a Next.js front end (`web/`) on the same Python engine, served from Vercel (`engine/`).

### Run locally

```bash
git clone https://github.com/laurencehw/fiscal-policy-calculator.git
cd fiscal-policy-calculator
pip install -r requirements.txt
streamlit run app.py          # Main policy calculator
streamlit run classroom_app.py  # Classroom mode
```

The repository pins Python `3.12` for local development via `.python-version`. CI verifies `3.10` through `3.13`, the `smoke` job exercises the Streamlit boot path before the full matrix, and the recommended Streamlit Cloud runtime is also `3.12`.

### Use the REST API

```bash
uvicorn api:app --reload
```

Key routes:

- `GET /presets` lists every preset, with its published score where one is on file.
- `POST /score` takes custom `income_tax`, `capital_gains_tax` and `corporate_tax` policies. `capital_gains_tax` covers long-term gains and qualified dividends and accepts a `realization_elasticity`. `corporate_tax` is priced on corporate profits and rejects a non-zero `income_threshold`. `payroll_tax` returns 400, because a payroll change cannot be written as one rate and one threshold: use `/score/preset`. A `duration_years` below 10 ends the change early. With `"dynamic": true` it and `/score/preset` add the app's dynamic view: `revenue_feedback`, `debt_service`, `dynamic_adjusted_impact` (conventional − feedback + debt service) and `dynamic_model`, plus per-year `debt_service` and `dynamic_effect`. `ten_year_deficit_impact` stays the conventional score either way.
- `POST /score/preset` routes preset scoring through the same preset factory used by the Streamlit UI, including specialized policy modules such as TCJA, credits, payroll, PTC, trade, and climate presets.
- `POST /score/tariff` scores a tariff that comes on top of the ones in force. The rate applies to every good, or to the goods of one `target_country`, and `import_base_billions` (at most 20,000) limits it to an amount of imports. A country the tables don't name is refused (422). The response carries `headline_basis: "conventional"` — `include_retaliation` and `include_consumer_cost` change only what `trade_summary` reports, never the headline.
- `POST /ask` poses a public-finance question to the Ask assistant and returns the full citation-grounded answer plus tool-call provenance, usage, and session id. Honors the same `X-API-Key` auth, daily-cost cap, and per-session limits as the Streamlit tab, and the two share one sqlite ledger when they run on one machine.
- `POST /ask/stream` streams the same response as Server-Sent Events: `event: token` frames carry the answer chunks and a terminal `event: done` frame carries the metadata payload.
- Score responses include a `credibility` block: the published figure the policy is compared with and the gap, how far the calculator has missed on policies of the same kind, an error range where there are enough tests to give one, the known limitations, and a `holdout_status` from the locked holdout list.
- `GET /validation/scorecard` exposes the consolidated revenue benchmark table, calibrated/generic/holdout counts, and a flattened `issues` list for material revenue benchmark problems.
- `GET /benchmarks` lists the nine published "Who pays" tables with the published and calculated share of every group, and a flattened `issues` list if any needs improvement.
- `GET /summary` combines health, distributional benchmarks, microdata coverage, auth status, and a flattened `issues` list for dashboards.
- `GET /readiness` (cached for 60 seconds; public output carries repo-relative paths only, never the server's absolute paths or interpreter) combines runtime, health, distribution benchmark, and revenue scorecard checks into one machine-readable verdict: `ready`, `ready_with_warnings`, or `not_ready`.
- `GET /health` exposes Python runtime compatibility, baseline vintage, IRS/FRED freshness, microdata coverage, fallback status, and a flattened health `issues` list.

Status-oriented endpoints use the same issue shape so dashboards can consume them without endpoint-specific parsing: `surface`, `severity`, `name`, `message`, and `details`.

### Use as a Python library

[`notebooks/example_usage.ipynb`](notebooks/example_usage.ipynb) goes through the library with tables and charts: a rate change of your own, the website's proposals and variations on them, who pays, the economy's response, two proposals together, and the comparisons with published scores. A test runs every cell and checks the scores against the website's.

A bare `FiscalPolicyScorer()` scores fiscal 2025-2034. The website uses fiscal 2026-2035, which is `FiscalPolicyScorer(start_year=2026)` with a policy that starts in 2026.

```python
from fiscal_model import FiscalPolicyScorer, TaxPolicy, PolicyType

# Score a custom policy
policy = TaxPolicy(
    name="Top Rate Increase",
    description="Restore 39.6% rate for income above $400K",
    policy_type=PolicyType.INCOME_TAX,
    rate_change=0.026,
    affected_income_threshold=400_000,
)

scorer = FiscalPolicyScorer()
result = scorer.score_policy(policy)

print(f"10-year cost: ${result.total_10_year_cost:,.0f}B")

# The view with economic feedback that the site, the API and Ask report beside
# the conventional score. The score itself does not change.
from fiscal_model.dynamic_view import run_dynamic_view

view, _macro = run_dynamic_view(policy, result)
print(f"Revenue feedback: ${view.feedback:,.0f}B")
print(f"Interest on existing debt: ${view.interest_on_existing_debt:,.0f}B")
print(f"Interest on added debt: ${view.debt_service:,.0f}B")
print(f"With economic feedback: ${view.dynamic_total:,.0f}B")
```

`score_policy(dynamic=True)` ran a second engine with other answers. It was removed in December 2026, and the call now stops with a message that names `run_dynamic_view` ([how the view works](docs/METHODOLOGY.md#dynamic-scoring)).

```python
# Score a pre-built proposal
from fiscal_model import create_tcja_extension

policy = create_tcja_extension(extend_all=True)
result = FiscalPolicyScorer().score_policy(policy)
print(f"TCJA extension: ${result.total_10_year_cost:,.0f}B")
```

```python
# OLG model for long-run analysis (55-cohort Auerbach-Kotlikoff)
from fiscal_model.models.olg import OLGModel, OLGParameters
model = OLGModel(OLGParameters())
result = model.analyze_policy(
    reform_overrides={"tau_k": 0.35},   # +5pp capital tax
    policy_name="Capital tax +5pp",
    start_year=2026,
)
print(result.summary())
```

---

## Architecture

```
Policy Definition → Static Scoring → Behavioral Offset (ETI) → Economic Feedback (optional)
                         ↓                    ↓                        ↓
                   ΔRate × Base         -ETI × w × static     Δoutput × 17 cents, and interest
```

### Module structure

| Module | Purpose |
|--------|---------|
| `scoring.py` | Public scoring facade re-exporting `scoring_engine.py` and `scoring_result.py` |
| `policies.py` | Public policy facade re-exporting `policies_core.py` and `policies_factory.py` |
| `baseline.py` | CBO 10-year budget projections |
| `dynamic_view.py` | The view with economic feedback that the website, the API and Ask report |
| `economic_feedback.py`, `household_response.py` | The steps behind it: demand, work, interest rates, capital and the budget, and how much each household works and spends |
| `distribution.py` | Public distribution facade over core, grouping, effects, engine, and reporting modules |
| `trade.py`, `tariff_model.py` | Tariffs as proposals, and the method that prices them good by good (CBO's), average cost per household, retaliation |
| `foreign_income.py` | Foreign profits and export income of American companies, from what today's two deductions cost |
| `international.py` | The rules before 2026 (GILTI, FDII, Pillar Two, UTPR), for two archived proposals and four older comparisons |
| `enforcement.py` | Money for the IRS and the tax it brings in, with the method CBO published in February 2024 |
| `pharma.py` | Drug pricing, Medicare negotiation |
| `corporate.py` | Corporate rate, pass-through, book minimum |
| `tcja.py`, `law_of_2017.py` | The 2017 tax law, part by part, from the tax under two laws on the same returns |
| `surtax.py`, `income_classes.py` | Surtaxes on all income, with one response for gains and another for other income, on the IRS's classes of income taken to each year |
| `credits.py` | CTC, EITC with phase-in/out |
| `estate.py` | Estate tax with exemption modeling |
| `payroll.py` | SS cap, donut hole, NIIT |
| `amt.py` | Individual and corporate AMT |
| `ptc.py` | ACA premium tax credits |
| `tax_expenditures.py` | Public tax-expenditure facade over core tables and policy factories |
| `employer_health_limit.py` | A limit on the income tax exclusion for employer health insurance, from what the exclusion costs |
| `models/macro_adapter.py` | Public macro adapter facade over CBO's published responses, the simple multiplier, a link to a copy of FRB/US that runs elsewhere, and scenario conversion |
| `models/olg/` | Overlapping generations model (Auerbach-Kotlikoff) and generational accounts |
| `microsim/` | Household tax calculator, and the household file it runs on |
| `long_run/` | Solow growth model |
| `models/state/` | Combined federal + state tax calculator (top 10 states) |
| `validation/compare.py` | Compatibility facade over the refactored validation core, scenarios, reporting, and specialized suites |
| `ui/` | Controller-based Streamlit UI with decomposed input, settings, runtime logging, and share-link helpers |
| `constants.py` | Shared constants, each marked as published or as the module's own |
| `parameter_registry.py` | The parameters on the website's Parameters page, each with its source or marked as an assumption |
| `classroom/` | Assignment engine, feedback, PDF export |
| `bill_tracker/` | The checked list of CBO estimates and each listed bill's record on congress.gov, plus the older app's bill database and its language-model prototype |
| `assistant/` | Ask assistant — system prompt, tool schemas, BM25 search over the sections of `assistant/knowledge/*.md` and the site's exported proposals, citation post-processor, cost meter, sqlite rate limiter, admin dashboard queries, share-link encoding |

### Data sources

- **IRS Statistics of Income** — Returns and income by size of income and filing status (Tables 1.1, 1.2 and 3.3), itemized deductions (Table 2.1), capital gains by tax rate (Table 3.5), deductions by state (Historic Table 2), and the corporate and estate tax tables
- **Census Bureau** — The household survey (CPS ASEC, March 2024) behind the "Who pays" tables and the credits, matched to IRS totals for 2023 and raised to later years with CBO's projection
- **Social Security Administration** — Covered earnings and workers by wage level, for proposals on the taxable maximum. How much pay is above it comes from CBO
- **JCT and Treasury** — Estimates of what tax breaks cost, where a proposal starts from one
- **FRED** — Holders of the federal debt for the site's Budget page, and look-ups by the Ask assistant (St. Louis Fed). No score uses it: GDP comes from CBO's tables
- **CBO Baseline** — 10-year revenue, spending, and deficit projections, **transcribed from CBO's own tables** in the [`US-CBO/cbo-data`](https://github.com/US-CBO/cbo-data) repository, pinned by commit and verified by SHA-256 per file. The default February 2026 vintage is [publication 61882](https://www.cbo.gov/publication/61882), *The Budget and Economic Outlook: 2026 to 2036*, through CBO's 51118 data release; it reproduces that report's own headlines (FY2026 -\$1,852.7B, FY2027-2036 -\$24,406.0B, FY2036 -\$3,115.4B). The app quotes **-\$23,143.3B** because it sums the same table over its own **FY2026-2035** window — CBO's headline ten-year window is FY2027-2036, so the two are different decades of one table rather than a disagreement. `VINTAGE_SOURCING` grades every vintage **per line**: February 2024's economic path is transcribed but CBO publishes no `ten_year_budget` file for that edition, so its budget levels remain a reconstruction and **its debt/GDP ratio is a mixture that should not be quoted**.
- **congress.gov API** — The last step of each bill on the Bill tracker's list, read every night
- **Anthropic Claude API** — Powers the Ask assistant (Sonnet 4.6 for answers, Haiku for follow-up suggestions). Optional — the rest of the app works without it.

---

## Ask assistant

The Ask page is a citation-disciplined Q&A interface over this model and 22 notes written from published sources. Tool-grounded; every numerical claim must trace to either an app tool call (scoring engine, baseline, validation scorecard, knowledge search, FRED query) or an authoritative URL from `web_search` / `fetch_url`. Unsupported `[^N]` markers are stripped automatically and surfaced as a defect.

### Configuration (env vars or Streamlit secrets)

| Variable | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Required to enable Ask. Set via env var or, for the older app, Streamlit Cloud Secrets (the app promotes `st.secrets["ANTHROPIC_API_KEY"]` to `os.environ` on first render). Without it, the tab shows a friendly "not configured" message with a typo-detecting diagnostic — no API-key input is ever shown to end users. |
| `ASSISTANT_DAILY_COST_CAP_USD` | `5.00` | Cap on spending across all visitors per UTC day; past it, new requests return a friendly "budget exhausted" message. |
| `ASSISTANT_MONTHLY_COST_CAP_USD` | `30.00` | Cap on spending across all visitors per UTC calendar month, so a run of full days cannot add up. A cap that is not a finite number of zero or more is ignored and its default used. |
| `ASSISTANT_SESSION_MESSAGE_CAP` | `20` | Per-session turn cap. |
| `ASSISTANT_SESSION_DAILY_CAP` | `30` | Answers to one session per UTC day. The website sends one id per visitor, so this caps each visitor. |
| `ASSISTANT_COOLDOWN_SECONDS` | `3` | Minimum spacing between turns from the same session. |
| `ASSISTANT_TURN_RESERVATION_USD` | `0.10` | Booked against the daily cap before a turn starts, then replaced by what the turn cost. |
| `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | unset | A Redis store that every copy of the server shares for today's spending and each session's turns. The names Vercel sets, `KV_REST_API_URL` and `KV_REST_API_TOKEN`, work too. It also holds the month's spending. **On Vercel or another serverless host Ask refuses every paid call without one**, because each copy would otherwise keep its own daily and monthly cap. |
| `ASSISTANT_ALLOW_LOCAL_LEDGER` | unset | Set to `1` to let a serverless host run Ask on its per-copy sqlite count anyway (a deliberate test only). |
| `ASSISTANT_DISABLED` | unset | Set to `1` to disable the assistant entirely (kill switch). |
| `ASSISTANT_USAGE_DB` | (auto) | Path to the sqlite `assistant_events` ledger. Defaults to a writable location under the repo or the user home; falls back to `:memory:`. |
| `ASSISTANT_ADMIN_TOKEN` | — | Optional. When set, visiting the older Streamlit app with `?admin=<token>` reveals a 💼 Admin tab with usage analytics. |
| `ASSISTANT_MODEL` | `claude-sonnet-4-6` | Override the Anthropic model id (e.g., for local Opus testing — not surfaced as a toggle in the UI to avoid runaway cost). |
| `ASSISTANT_SHOW_TOOLS` | unset | Set to `1` to surface a developer expander listing every tool call per turn. Off by default — readers see only the answer and citation footnotes. |

### The assistant's notes

`fiscal_model/assistant/knowledge/` holds 22 notes, one subject each. A search returns the sections that match a question whole, with the link printed beside each figure, and the assistant may cite those links. The folder's `README.md` has the rules for writing a note. To start one from a web page or PDF:

```bash
python scripts/refresh_knowledge.py \
    --url https://www.taxpolicycenter.org/publications/<slug> \
    --slug tpc_<topic>_<year> \
    --title "Full title from the page" \
    --org TPC --year 2026 \
    --keywords "tpc, distribution, tcja, decile"
```

It fetches the page (or PDF, via `pdfplumber`) the way the assistant's `fetch_url` tool does, and writes a file with the page's text for you to read and replace. cbo.gov and ssa.gov often answer a script with 403; open those pages in a browser and write the note by hand.

### Smoke testing

A 3-scenario live smoke test costs ≈$0.04 and verifies the streaming tool-use loop, citation discipline, and cost meter against real Anthropic:

```bash
python scripts/smoke_ask_assistant.py        # all 3 scenarios
python scripts/smoke_ask_assistant.py --only 1   # one scenario
```

### Health / readiness integration

The `/health` response carries an `assistant` component reporting three sub-signals (API key, knowledge corpus size, usage db reachability). It is *not required* — a missing API key on a CI runner or dev box reports as "degraded" without dragging overall health or readiness to `not_ready`. The `/readiness` payload includes the same component with `required=False`.

---

## Methodology

The website explains how each kind of proposal is scored ([Methods](https://fiscal.lwilsesamson.com/methods)) and lists the parameters, each with its source or marked as an assumption ([Parameters](https://fiscal.lwilsesamson.com/parameters)). [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) has the full detail. Key parameters:

| Parameter | Default | Source |
|-----------|---------|--------|
| Elasticity of Taxable Income | 0.25 | Saez, Slemrod & Giertz (2012) |
| Capital gains elasticity, lasting | 0.72 at a 22% tax rate | U.S. Treasury, as reported in CRS R41364 (2026), Table 1 |
| Capital gains elasticity, first year only | 1.20 more at a 22% tax rate | An assumption, with its size from Dowd, McClelland & Muthitacharoen (2015) |
| Profit shifting: corporate profits lost per point of tax rate | 0.8% | Heckemeyer & Overesch (2017) |
| Economic feedback: output from a dollar of demand | \$0.97 in the quarter it is spent, \$0.50 over two years | CBO working paper 2026-01 |
| Economic feedback: hours worked | 0.31% to 0.22% more for 1% more of what a worker keeps, from the lowest tenth of earners to the highest | CBO working paper 2026-06 |
| Economic feedback: interest rates | 1.5 basis points for each point of GDP in federal debt | CBO working paper 2026-01 |
| Economic feedback: revenue from a dollar of output | 17 cents | CBO's rules of thumb, April 2026 |
| Corporate tax, who bears it | Published shares by income class, 2031 | JCT memorandum, August 3, 2021 |

The view with economic feedback works through demand, work, interest rates, capital and the budget with responses that CBO has published (`fiscal_model/economic_feedback.py`). It adds three lines to the conventional score, which stays the headline: the revenue that a changed economy brings in or loses, the interest on the debt that is there anyway, and the interest on the added debt. Tariff pages use CBO's own estimate instead. Beside CBO's estimates for three laws every line has the right sign, but what the economy does to the deficit is 39%, 69% and 74% away ([the comparison](docs/METHODOLOGY.md#beside-three-estimates-by-cbo)). The website, the API and the Ask assistant run the same code (`fiscal_model/dynamic_view.py`). The Streamlit app also offers a simple Keynesian multiplier under ⚙.

The **Multi-Model Comparison** pilot (Scoring Models tab) runs the same preset through **CBO-Style** and **TPC-Microsim** when the policy maps to microsim reforms (income-tax rates, CTC, EITC, SALT, AMT exemption). TPC-Microsim is the first year's total of the proposal's own "Who pays" calculation, counted for every year. Specialized families such as corporate, OASDI payroll, and estate still score on CBO-Style; TPC reports **not representable** instead of inventing agreement. See `fiscal_model.models.capabilities`.

### Parameter sensitivity

How people respond is the least certain part of a score. Each row changes one assumption and leaves the rest alone. The figures are ten-year effects on the deficit for fiscal 2026-2035, and the middle column is what the calculator uses.

| Assumption | Proposal | Weaker response | Used | Stronger response |
|---|---|---:|---:|---:|
| Elasticity of taxable income: 0.12, 0.25, 0.40 | Top rate raised to 39.6% above \$400,000 | -\$576B | -\$514B | -\$442B |
| Response of capital gains: 0.50, 0.72, 1.00 | 2 points more on all long-term gains and qualified dividends | -\$159B | -\$90B | -\$5B |
| Profit shifting: 0.4, 0.8, 1.2 | Corporate rate raised to 28% | -\$1,029B | -\$900B | -\$770B |

The range for taxable income is the one in Saez, Slemrod and Giertz (2012). The other two ranges are illustrations. [Tailor](https://fiscal.lwilsesamson.com/tailor) lets you change the first two for a proposal of your own. `tests/test_readme.py` recomputes the table.

### When to use this model

- **Directional policy analysis** — Order-of-magnitude estimates for comparing proposals
- **Teaching fiscal policy** — Classroom mode with 8 structured assignments
- **Rapid prototyping** — Quickly score new proposals before detailed CBO/JCT analysis

### When NOT to use this model

- **Official scoring** — Use CBO/JCT for legislative budget estimates
- **Precise distributional analysis** — The "Who pays" tables for income taxes add up returns made from a Census survey and matched to IRS totals. The returns above \$1 million are built from IRS averages, and a few proposals show a published table instead
- **State-level precision** — Ten states only, with local taxes, state credits and many state rules left out
- **Effects on the economy** — The view with economic feedback puts published responses one after another. It is no model of the whole economy, and it leaves out inflation, saving and most changes in productivity

### Known limitations

1. **The household file starts from a survey** — The "Who pays" tables for income taxes and the scores of household credits add up families from the Census Bureau's survey of March 2024. People are sorted into tax returns by CBO's published rules, and high incomes that the survey misses are added from IRS tables. The returns that are filed are matched to the IRS's for 2023, by class of income and filing status, and hold **98.6% of its returns and 100.9% of its income**. In each class of income they also match the IRS's amount of each kind of income, its number of returns with a child credit, and its number of workers without children who get the earned income credit. The amounts have to be matched because people tell the survey too little about their pensions, benefits, gains and profits. How many people have each kind is less good: the file has 12 million returns with a profit from the owner's own business, and the IRS has 21 million. Families that file nothing stay in. A table for a later year gives the file CBO's numbers of children, adults and returns, its amount of each kind of income and its shares of the highest incomes, and uses that year's tax law. The survey does not ask who itemizes, so deductions are drawn from IRS figures for each class. `python scripts/run_validation_dashboard.py --calibrate-cells` prints the match
2. **Simplified corporate pass-through** — Pass-through income not fully modeled
3. **State modeling approximate** — Ten states only. The rate curves are for one single filer with wages, and local taxes and state credits are left out
4. **Economic feedback is a scenario** — The responses are CBO's, but beside CBO's own estimates for three laws the amounts are far off. On 40 of the 77 pages the calculator can't work out how much more or less people would work, and counts no change
5. **Aging source data** — Individual returns are for tax year 2023, corporate returns and deductions by state for 2022. Scores grow them with CBO's projections
6. **Distributional tests are still narrow** — Nine published tables, with average gaps of 0.5 to 3.9 share points. The SALT cap is the weak one: returns above \$1 million get 40% of the tax cut here and 52% in the Joint Committee's table. No published table was found for the limit on gifts, only one for the whole deduction, and the household file comes close to that one. The investment tax on active owners goes by the IRS's count of S corporation profits and has no published table either. The highest fifth of families gets about half the share of the deductions for tips and overtime that the Tax Policy Center gives it

### Data freshness

| Source | Vintage | Update cadence |
|--------|---------|----------------|
| IRS Statistics of Income | 2023 for individual returns, 2022 for corporate returns and for deductions by state | Once a year, after the IRS release |
| Household survey (CPS ASEC) | March 2024, incomes of 2023 | By hand |
| Social Security wage statistics | 2025 | Once a year |
| CBO Baseline | February 2026 (publication 61882, transcribed from `US-CBO/cbo-data`) | When CBO publishes a new projection ([steps](docs/BASELINE_ROLLOVER.md)) |
| FRED macro data | Live / cached / bundled seed | Daily when API key is set; bundled seed covers offline smoke/readiness paths and warns after 120 days |
| congress.gov, for the bills on the tracker's list | The last night it answered; an older reading carries its date | Every night (`.github/workflows/update-bills.yml`) |

---

## Development

### Runtime contract

- Supported package range: Python `3.10` to `3.13`
- Local default: `.python-version` -> `3.12`
- Recommended Streamlit Cloud runtime: `3.12`
- Current CI contract: passing `smoke` job plus full `3.10`-`3.13` matrix on `main`
- The `/health` response includes a `runtime` component and marks unsupported Python versions, such as `3.14`, as `degraded`.
- Deployment checklist and incident guide: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)

### Run tests

```bash
pip install -r requirements.txt pytest pytest-cov
# With the Anthropic key unset: some tests would otherwise call the live API
ANTHROPIC_API_KEY= python -m pytest tests/ -q
ANTHROPIC_API_KEY= python -m pytest tests/ --cov=fiscal_model
```

### Verify against CBO/JCT scores

```bash
python -c "from fiscal_model.validation import run_validation_suite; run_validation_suite()"
```

### Verify release readiness

```bash
python scripts/check_readiness.py
python scripts/check_readiness.py --strict
python scripts/check_readiness.py --json > readiness-report.json
```

Default mode exits non-zero only when the verdict is `not_ready`. Strict mode is the CI release gate: it still reports every warning, but only blocks on actual failures or non-environmental warnings. A tracked FRED seed keeps isolated CI runners off the hardcoded GDP fallback; if the seed and cache are both unavailable, offline FRED/cache fallback warnings remain visible without failing strict CI.

### Refresh bundled FRED seed

The tracked FRED seed is refreshed from live FRED only; it never writes cache or
fallback values into the committed snapshot.

```bash
export FRED_API_KEY="..."
python scripts/refresh_fred_seed.py --observations 8
python scripts/check_readiness.py --strict
```

A scheduled GitHub Actions workflow runs monthly and opens a pull request when
`fiscal_model/data_files/fred_seed.json` changes. Configure the repository
secret `FRED_API_KEY` so the workflow can refresh the seed before the 120-day
freshness window expires.

### Verify public app availability

```bash
# Optional: override default URL used by the check
export FISCAL_POLICY_APP_URL="https://your-app.streamlit.app"

python scripts/check_public_app.py
```

The scheduled GitHub Actions public-health workflow runs the same check every six hours. Override the target deployment with the repository variable `FISCAL_POLICY_APP_URL`.
For an artifact-friendly report, run `python scripts/check_public_app.py --json`.

### Lint

```bash
pip install 'ruff==0.15.8'
ruff check bill_tracker classroom engine fiscal_model scripts tests app.py api.py app_pages components classroom_app.py
```

### Reproducibility (dependency lock strategy)

- `requirements-lock.txt` pins every dependency for the Python `3.12` production/runtime path.
- The `smoke` CI job installs from `requirements-lock.txt`, so lockfile breakage is exercised before the full matrix suite runs.
- The broader `3.10`-`3.13` matrix still installs from `requirements.txt` to verify the supported version range.
- [`CONTRIBUTING.md`](CONTRIBUTING.md#reproducible-installs-via-requirements-locktxt) has the steps to refresh it with `uv`.

### Deployment smoke tests

- GitHub Actions now runs a dedicated `smoke` job for `app.py` and the core Streamlit controller path before the full matrix suite.
- The smoke suite is `tests/test_app_entrypoints.py` plus `tests/test_ui_controller_smoke.py`.
- The `readiness` job runs `python scripts/check_readiness.py --strict` on Python `3.12` and uploads `readiness-report.json`.
- The `smoke` job also runs `python scripts/check_streamlit_boot.py --timeout 45`, which starts Streamlit locally and checks the calculator and classroom-mode URLs return the app shell.
- The `validation-dashboard` and `public-app-health` workflows upload JSON artifacts with flattened `issues` arrays for monitoring and release triage.

### Project structure

```
fiscal-policy-calculator/
├── web/                      # The live site (Next.js)
├── engine/                   # Deploys api.py on Vercel for the live site
├── site_data/                # Scores, checks and snapshots exported every night for the site
├── api.py                    # FastAPI endpoints
├── app.py                    # The frozen Streamlit app: router + legacy-URL shim
├── app_pages/                # Its pages (ask, build, tailor, explore, …)
├── components/               # Its shared frame: chrome.py, cards.py, results.py
├── classroom_app.py          # Classroom mode Streamlit app
├── fiscal_model/             # Core scoring engine
│   ├── ui/                   # Streamlit UI components
│   │   └── tabs/             # Page bodies + result sub-views
│   ├── composer/             # Values vector, archetypes, deterministic selector
│   ├── preset_ids.py         # Stable preset ids, exclusive groups, values tags
│   ├── models/               # The view with economic feedback, OLG model, state taxes
│   ├── microsim/             # Household tax calculator and household file
│   ├── long_run/             # Solow growth model
│   ├── data/                 # IRS SOI, FRED, capital gains loaders
│   ├── validation/           # CBO score comparison framework
│   └── constants.py          # Shared constants
├── classroom/                # Assignment engine, feedback, PDF export
├── bill_tracker/             # CBO's estimates of listed bills and where each bill stands
├── notebooks/                # A worked example of the library
├── scripts/                  # Data transcription, validation reports, the nightly export
├── tests/                    # Automated test suite
├── docs/                     # Methodology, architecture docs
├── planning/                 # Roadmap, session notes
└── pyproject.toml            # Project config, ruff, pytest
```

---

## REST API

The project includes a FastAPI REST API for programmatic access:

```bash
uvicorn api:app --reload        # Start API server
# Visit http://localhost:8000/docs for interactive Swagger documentation
```

Endpoints include `/score` (custom policies), `/presets` (list pre-built proposals), and `/score/tariff` (tariff scoring).

For production deployments, set `FISCAL_API_KEYS=label1:secret1,label2:secret2` to require an `X-API-Key` header on scoring endpoints. Give every key a label: labels are written to the structured request log, so a key configured without one (or with a label identical to its secret) is logged as `unlabelled-key-<n>`, its position in the list, and never as itself. Rate limiting is always on (defaults: 60/min with burst 20, per-key when auth is on, per-IP otherwise). See [`docs/CHANGELOG.md`](docs/CHANGELOG.md) for the full API-hardening reference.

---

## Documentation

- [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) — three-stage scoring, parameter citations, behavioral and dynamic assumptions
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — module layout, dependency graph, extensibility patterns
- [`docs/VALIDATION.md`](docs/VALIDATION.md) — every comparison with a published estimate, and the rules for them
- [`planning/METHODOLOGY_RECORD.md`](planning/METHODOLOGY_RECORD.md) and [`planning/VALIDATION_RECORD.md`](planning/VALIDATION_RECORD.md) — how the methods and the comparisons got where they are, two records
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — Streamlit Cloud + custom deployment notes
- [`docs/CHANGELOG.md`](docs/CHANGELOG.md) — material changes to features and the API
- [`planning/ROADMAP.md`](planning/ROADMAP.md) — what comes next. The plan and the outcome of each finished piece of work are in [`planning/lanes/`](planning/lanes/)

---

## Contributing

Contributions welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup instructions and guidelines.

The weakest parts of the calculator are where help would matter most:

- **The household file** — it has the IRS's amount of business profits, but 12 million returns with a profit from the owner's own business where the IRS has 21 million, so too few small businesses
- **The state and local tax deduction** — on today's law, ending the cap comes out about 32% above Tax Foundation's estimate, and most of that gap is unexplained
- **Tariffs** — the ones on patented drugs and certain chips have no public list of goods to price, and no tariff has a "Who pays" table
- **Published figures for tax cuts** — none of the option checks is a tax cut

Please open an issue first to discuss significant changes.

---

## References

1. Saez, Slemrod & Giertz (2012). "The Elasticity of Taxable Income." *JEL*, 50(1).
2. Auerbach & Gorodnichenko (2012). "Measuring Output Responses to Fiscal Policy." *AEJ: EP*, 4(2).
3. Christiano, Eichenbaum & Rebelo (2011). "When Is the Spending Multiplier Large?" *JPE*, 119(1).
4. CBO (2026). "The Budget and Economic Outlook: 2026 to 2036."
5. Treasury (2024). "General Explanations of the Administration's FY2025 Revenue Proposals."
6. CBO (2026). Working papers [2026-01](https://www.cbo.gov/system/files/2026-02/61257-KeyMethods.pdf), on its methods for the economic effects of fiscal policy, and [2026-06](https://www.cbo.gov/publication/62267), on taxes and the supply of labor.
7. Auerbach & Kotlikoff (1987). *Dynamic Fiscal Policy*. Cambridge University Press.

---

## Citing

Cite a single figure with the "Cite as" line on its page, and a set of figures with its frozen snapshot id (see [fiscal.lwilsesamson.com/data](https://fiscal.lwilsesamson.com/data)). For the calculator as a whole, GitHub's "Cite this repository" reads [`CITATION.cff`](CITATION.cff). [`docs/DATA_RELEASES.md`](docs/DATA_RELEASES.md) explains how a release is cut and archived on Zenodo with a DOI.

## License

[MIT](LICENSE)
