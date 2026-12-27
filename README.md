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

1. **Static scoring** — Direct revenue effect of rate/policy changes using IRS Statistics of Income data
2. **Behavioral adjustment** — Taxpayer response via the Elasticity of Taxable Income (ETI = 0.25, [Saez et al. 2012](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf))
3. **Dynamic feedback** *(optional)* — GDP, employment, and interest rate effects using FRB/US-calibrated multipliers

### 66 pre-built proposals across 13 policy areas, plus an illustrative group

| Category | Examples | Count |
|----------|----------|-------|
| TCJA / Individual | Full extension (+\$3.9T), rates only, no SALT cap | 4 |
| Income Tax | 5-point surtax above \$1M, 3-point surtax above \$2M, top rate to 45%, 2-point Medicare surcharge on high earners, 2-point rate cut above \$50K, 5-point cut in every rate | 6 |
| Corporate | Rate raised to 28% (-\$900B), rate cut to 15% (+\$874B) | 2 |
| International Tax | Foreign profits at the full rate (-\$292B), FDII export deduction ended, Pillar Two and Biden package (both archived) | 4 |
| Tax Credits | 2021 child credit restored (+\$700B), 2021 credit for workers without children (+\$146B) | 3 |
| Estate Tax | TCJA extension, \$3.5M exemption and 45% rate, full repeal | 3 |
| Payroll / SS | Donut hole, eliminate cap, 13.4% rate, chained-CPI COLA, retirement age 68, state and local coverage, NIIT on active owners (-\$300B) | 8 |
| AMT | Extend TCJA relief, repeal individual/corporate | 3 |
| ACA / Healthcare | Extend enhanced PTCs, repeal all PTCs | 2 |
| Tax Expenditures | SALT cap, employer health limit (-\$525B), gains taxed at death (-\$368B), charitable, tips, overtime, senior and car-loan deductions after 2028 | 9 |
| IRS Enforcement | \$5B a year more for audits (-\$85B after its cost), the 2022 law's IRS money (archived) | 2 |
| Trade / Tariffs | End the tariffs added since January 2025 (+\$1.54T), only the July 2026 ones on 60 economies, only those on metals or on cars, two more points on all imports; five older tariffs (archived) | 10 |
| Climate / Energy | IRA clean-energy credit repeal, carbon tax (\$25 and \$50/ton), EV credit repeal, IRA credit extension | 5 |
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
        &baseline=february2026&engine=frbus_lite&spec=506d91e321f8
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
      &baseline=february2026&engine=frbus_lite&spec=424a0fef5bce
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
- **Classroom Mode** — 8 assignments on the site's `/classroom` (intro → advanced), Laffer curve explorer, PDF export; the Streamlit version runs with `streamlit run classroom_app.py`
- **Bill Tracker** — CBO's estimates for a checked list of bills, each read in CBO's own document, beside the bill's last step from congress.gov
- **Shareable links** — Every proposal, custom change and package has its own address
- **Shareable Ask answers (older Streamlit app)** — Each assistant turn has a 🔗 Share button that generates a self-contained URL (gzip+base64 encoded payload, no backend state required) so recipients see the exact Q+A on open
- **Admin dashboard for Ask usage (older Streamlit app)** — Token-gated `💼 Admin` tab (URL `?admin=<token>` matching `ASSISTANT_ADMIN_TOKEN`) surfaces today's spend, 30-day cost/turn series, tool-usage frequency, cache-hit ratio, and recent-turns table read live from the `assistant_events` sqlite ledger
- **Evidence beside each result** — A result shows the published figure it is checked against, how far the calculator has missed on proposals of that kind, and the known limits

### Model maturity

This project is a **validated scoring core with experimental interfaces around it**, not a flat pile of equally-trusted features. Read each tier accordingly:

| Tier | What it covers | Trust level |
|------|----------------|-------------|
| **🟢 Core — validated** | Revenue scoring (static + behavioral), distributional analysis (return-level CPS microsim, or a published table where one fits the proposal), dynamic scoring (calibrated to FRB/US, and not checked against any published dynamic score) | Benchmarked against published scores from CBO, JCT, Treasury and SSA, plus TPC, PWBM, the Tax Foundation, CRFB, Penn Wharton and RAND where no agency scored the policy. **Honest accuracy is published, not just the flattering cases:** fitted calibrated reference models use a published amount, or one that was set from an existing figure for the policy, so how close they come is not a test (**8.2% over 22 benchmarks**; **9.1% over the 18** whose figure a document prints) and the calculated "Who pays" split sits 0.9 to 6.9 share points from four published tables, worst for the SALT cap, while **55 *unfitted* module reconstructions miss by 25.3% mean** (**25.4% over the 53** whose figure a document prints) — **a figure that must never be quoted on its own line**, because two targets were *withdrawn* in Wave D and the same tier with them held in place at the error they carried on the day they were withdrawn is **38.4% over 57**, printed on the line beneath for exactly that reason; genuine *out-of-sample* predictions across **44** pre-registered cases run **11.5% mean error, 9.1% median, 33/44 within 15%, 40/44 within 25%** (`python scripts/cold_holdout.py`), and that tier is itself **eight policy classes running 4.6% to 18.6%**, each gated separately in CI. It read 10.5%, 34/44 and 41/44 until 2026-12-22, when incomes above \$400K were counted correctly and Treasury's 39.6% proposal was priced on the law Treasury used; that one row went from 1% to 39% off, because two errors had been cancelling (`planning/lanes/REVIEW_income_class_split.md`). The tier read 18.0% and 35/44 until PR #173 priced three corporate rows on the CBO Outlook their own *Options* editions name — the same 44 rows, so that step is a vintage correction and not a new battery. **Never quote the pre-R3 22 @ 11.8% line as current** — lane R3 added 22 rows from CBO's 2018/2020/2022 *Options* volumes; the mean rose because the yardstick grew, not because any prior score moved. The battery had earlier shrunk from 26 rows to 22 in Wave E because four targets turned out to be in no publication; a smaller battery is a weaker test, and a larger one is a harder test. |
| **🟡 Specialized — calibrated, narrower** | The 14 policy-area modules (TCJA, corporate, international, estate, payroll, AMT, PTC, tax expenditures, enforcement, pharma, trade/tariff, climate), state-level modeling (top-10 states), OLG generational model | Most modules work a score out from tax data and published inputs. A few repeat a published score or use an amount that was set from one, and the proposal's page says so. Trustworthy as transparent reconstructions and for directional comparison; not independent confirmation. The state model leaves out local taxes and state credits. The OLG model gives the direction of an effect and a rough size: its starting point meets its target for the capital stock, and [METHODOLOGY](docs/METHODOLOGY.md#overlapping-generations-model) shows how far the results move with each assumption. |
| **🔵 Exploratory — interfaces & pipelines** | Ask assistant, Bill Tracker, Classroom Mode, multi-model pilot platform, admin dashboard, share links | Reading, teaching, and data-plumbing layers *over* the model — useful and guard-railed (e.g. the assistant is citation-disciplined and cost-capped), but **not themselves validated estimates**. The language-model prototype in `bill_tracker/` is demo-grade, and nothing runs it. |

The dividing line is deliberate: investment goes into the green core's correctness and honest validation first; the blue tier exists to make the core usable and explorable, and is held to a UX/safety bar rather than an accuracy bar.

### Validation

Revenue validation comes in **two epistemically different kinds**, and we report them separately because conflating them overstates the model's predictive power. (Reproduce both tables live: `python scripts/cold_holdout.py`.)

#### 1. Out-of-sample predictions — the genuine test

These policies are scored **bottom-up from IRS SOI** filer counts and incomes via raw rate/threshold auto-population, with **no fitting to the official target**. This is the only tier that measures real predictive accuracy.

Fifteen of the original 22 cases — now **44** after lane R3 added 22 rows from CBO's 2018, 2020 and 2022 *Options* volumes — are the [CBO *Options for Reducing the Deficit: 2025-2034*](https://www.cbo.gov/publication/60557) battery — **15 alternatives across 12 of that report's 76 options** are expressible by the uncalibrated path; the other **64 options** carry a one-line exclusion reason. Option 56 joined in Wave 3: it had been excluded for **leakage**, because the only path that could score a cap on the employer-health exclusion ran through a module annual fitted to that same reform, and lane L6 removed that dependency — a percentile cap is now the yearly cost of the exclusion times a share read off a premium distribution. Two leakage exclusions remain (Options 53 and 62). Selected rows (full table and per-case error causes in [`docs/VALIDATION.md`](docs/VALIDATION.md)):

The original 22, sorted by error, with the figures as of 2026-12-22. The live battery is **44**; the 22 added rows are in [`docs/VALIDATION.md`](docs/VALIDATION.md). Nothing is omitted: a battery that showed only its good rows would not be a validation, and the four cases Wave E withdrew are named underneath rather than quietly dropped.

| Policy | Official | Model | Error | Source |
|--------|---------:|------:|------:|--------|
| Cut international affairs 25% | -\$187B | -\$187B | 0% | CBO Options #37 |
| IIJA 2021 (discretionary component) | +\$415B | +\$414B | 0% | CBO, S.Amdt. 2137 (scored FY2022-2031) |
| All ordinary rates +1pp | -\$1,185B | -\$1,182B | 0% | CBO Options #45 |
| Top four brackets +2pp | -\$570B | -\$566B | 1% | CBO Options #45 |
| Cut selected nondefense discretionary | -\$339B | -\$333B | 2% | CBO Options #42 |
| End national community service | -\$10B | -\$11B | 3% | CBO Options #38 |
| Corporate rate +1pp (21%→22%) | -\$136B | -\$145B | 7% | CBO Options #64 (JCT estimate) |
| AGI surtax 1pp (>\$20K single) | -\$1,440B | -\$1,339B | 7% | CBO Options #46 |
| New 1% payroll tax (all earnings) | -\$1,282B | -\$1,378B | 8% | CBO Options #61 |
| New 2% payroll tax (all earnings) | -\$2,540B | -\$2,745B | 8% | CBO Options #61 |
| Tighten Pell grant eligibility | -\$22B | -\$20B | 8% | CBO Options #39 |
| AGI surtax 2pp (>\$100K single) | -\$1,051B | -\$961B | 9% | CBO Options #46 |
| Treasury 39.6% + step-up repeal | -\$322B | -\$291B | 10% | Treasury (Green Book FY2022 row, scored FY2022-2031) |
| Social Security Fairness Act (WEP/GPO repeal) | +\$196B | +\$215B | 10% | CBO, H.R. 82 |
| LTCG + qualified dividends +2pp | -\$103B | -\$92B | 10% | CBO Options #47 |
| Cut certain state and local grants | -\$67B | -\$74B | 11% | CBO Options #43 |
| Fiscal Responsibility Act (discretionary caps) | -\$1,332B | -\$1,170B | 12% | CBO, H.R. 3746 |
| Limit the income-tax employer-health exclusion | -\$697B | -\$608B | 13% | CBO Options #56 |
| Biden capital income at ordinary rates | -\$289B | -\$337B | 17% | Treasury (Green Book FY2025 row) |
| 1pp all brackets | -\$1,081B | -\$1,320B | 22% | CBO Options 2023-2032 #13 alt 1 (JCT estimate) |
| Tax accrued gains at death | -\$536B | -\$346B | 35% | CBO Options #51 |
| Biden top rate 39.6% (\$400K+) | -\$246B | -\$151B | 39% | Treasury (Green Book FY2025 row) |

**Every row above is a `line_item` — a figure read off a published table.** That is new: until Wave E, five rows carried targets nobody had published, and the provenance lane took each to the documents. One was **superseded** — `1pp all brackets` moved from a -\$960B "JCT rule of thumb" onto CBO publication 58164's Option 13 alternative 1, **-\$1,081B** over FY2023-2032 (report p. 72), and fell 25% → 14%. Four were **retired**, and are listed in the next paragraph rather than hidden. Note that `1pp all brackets` and `All ordinary rates +1pp` still score the **same reform**, but now against two figures CBO itself published two years apart — -\$1,081B and -\$1,185B, **9.6% apart**. The model's two answers are 11.7% apart the other way, because the older option is still scored on the February 2026 baseline and the newer one on February 2024 (`docs/BASELINE_ROLLOVER.md` lists the rows with no baseline of their own). Do not read the pair as two independent predictions.

**Four cases were withdrawn in Wave E, and a withdrawn case is never deleted.** The Warren ultra-millionaire surtax 3pp, the Medicare surcharge 2pp, the 5pp top rate above \$1M and the 2pp cut above \$500K keep their rows in `fiscal_model/validation/preregistered.py` with `retired=True`, their model figures, their withdrawn targets and the full record of the search that failed. **All four were withdrawn for absence of a document, none for the size of its error**, and the rule runs both ways: the corporate row at 7% is inside 15% and is not at risk, because its target exists. The Medicare surcharge is the proof — it scored **1.2% from the figure Treasury actually prints**, and was withdrawn anyway because Treasury prints that figure for a **1.2 percentage-point** reform where this row applies 2pp; restated on the document's own rate it reads **39% under**, so the retirement *raised* this battery's honest error while lowering its mean. Two costs are recorded rather than absorbed: the withdrawn 2pp cut was the battery's **only rate cut and only positive target**, so it no longer tests the direction a Tailor user most often asks about, and the AGI-inclusive class is down to **two rows**.

**44 out-of-sample cases, mean abs error 11.5%, 33/44 within 15%, 40/44 within 25%** (median 9.1%; `python scripts/cold_holdout.py`). Until 2026-12-22 the same 44 rows read 10.5%, 34/44 and 41/44. Nearly all of that step is one row, Treasury's 39.6% top-rate proposal. The model had been undercounting incomes above \$400K and pricing the proposal as a 2.6-point rise in every year, although the 39.6% rate was already due back in 2026 under the law Treasury scored it against. The two errors cancelled to 1.3%. With both fixed the row is 38.8% low (`planning/lanes/REVIEW_income_class_split.md`). Before PR #173 (2026-09-13) the same 44 rows read 18.0% and 35/44: three pre-2024 corporate rows had been walking the February 2024 receipts path backwards into years it does not cover, and now read the Outlook their own edition was priced on. **Do not quote the pre-R3 22 @ 11.8% line as current**: lane R3 (PR #169) added 22 rows from CBO's 2018, 2020 and 2022 *Options* volumes, every prior row byte-identical, and the mean rose because the battery grew. The earlier fall from 26 cases at 14.5% to 22 at 11.8% was a smaller battery, not a better model. There is deliberately no single "validated within X%" figure: the distribution has a tight core and a long tail, and it is **eight policy classes** rather than one — payroll 18.6% (8), ordinary rate change 12.6% (11; 9.0% before the Treasury row was re-priced, 15.0% before lane SSG's bracket-specific behavioural offset), capital gains 14.1% (7), corporate 8.7% (n=4, calibrated to Tax Foundation and PWBM; 40.3% before the credit-factor lane, 71.6% before PR #173), AGI-inclusive surtax 6.5% (4), enacted-law spending 7.4% (3), tax-expenditure 7.1% (2), discretionary spending 4.6% (5). **Two of those class means fell by composition rather than accuracy**: AGI-inclusive surtax lost four of its six rows to the retirements, and what is left is the two CBO Option 46 rows. **Ordinary rate change then rose 12.9% → 13.8% in Wave F**, on one row and by design: Wave F gave `Top four brackets +2pp` CBO's own year-indexed statutory bracket schedule — including the 2026 revert, which moves joint floors down 3.5% while head-of-household floors rise 65.5% — and the row went 14% → **18%**, a regression registered before the file was opened. Its CI ceiling was **not** raised with it. **Each class now carries its own CI ceiling** (`--max-class-mean-error`), because a pooled mean cannot see one class regressing while the others carry it — which is what happened to the Medicare surcharge in Wave 7 and to the Warren surtax in Wave B. The model lands within 25% on every ordinary and AGI-inclusive *rate* change except Treasury's 39.6% proposal (0-25%, against 39%) and predicts discretionary funding changes — now scored through a budget-authority-to-outlay spend-out model — well too (CBO Options spending rows 0-11%, the three enacted-law components 10-18%). The one **tax-expenditure cap** in the tier, CBO Option 56, lands at **13%** since Wave 4 gave its excess share CBO's own chained-CPI indexation instead of evaluating it once at the start year; what is left is named rather than tuned — about half of it is a **base omission** (CBO caps premiums *and* FSA/HRA/HSA contributions, and the repository's premium distribution has no account dimension) and about a fifth a **behavioural offset whose direction is now sourced and whose magnitude is not** (Wave 7 read the direction off CBO 60557 Option 56's own text; the elasticity's size remains unsourced, here and on the module's other four reforms).

**Payroll left the tail in Wave 5, and the fix was arithmetic rather than incidence.** The plan had scoped the two CBO Option 61 rows as an employer-share-and-income-tax-offset problem; CBO's own option text says the new tax "would be paid entirely by employees", so that offset does not exist. The real defect was a base built as Medicare receipts divided by 2.9% — a rate that does not raise all of them, because the 0.9% Additional Medicare Tax sits on a far smaller base. Pricing the base as CBO's own wage path times the Trustees' covered-earnings ratio took the two rows **54-56% → 7.5% / 8.1%**, the largest single move of the wave.

**Gains at death left the tail in two steps, and Wave 5 put part of it back on purpose.** Wave 2 replaced a flat \$54B/yr constant with decedent wealth × an unrealized-gain share by estate size, taking CBO Option 51 from 84% to 8%. Wave 4 then gave the death channel the six carve-outs a realization-at-death proposal does not tax — spousal, charitable, the §121 residence exclusion, tangible personal property, a family-business deferral and the per-donor exclusion, applied *after* the others — plus a rate response at death: the Green Book FY2025 row fell 135% → 17%, the FY2022 row 218% → 0.2%, and Option 51 rose 8% → **19%, worse, and pre-registered as a regression** because its 8% had been bought by taxing charitable bequests and small decedents' housing gains that no such regime reaches. **That 0.2% was never accuracy**: its own lane recorded it as two errors cancelling, one of which was a tax-year-2023 realizations base priced unchanged in every year of the window. Wave 5 removed that error — the realizations base is now grown with the accrued-gains stock it is a flow off — so the FY2022 row reads **43%** and the FY2025 row **31%**, both over-predicting and both pre-registered as regressions. **28.7 of the FY2022 row's 43.3 points turned out to be the window it was scored on** — not the "about 17" this file used to say, because the old figure discounted only the rate channel — and PR #126 moved it onto the ten fiscal years its own document covers, taking it to 18%. **Wave C then fixed the decedent headcount and the channel moved a fourth time, in both directions at once.** `estate_flow_rate` was Poterba & Weisbenner's *dollar* flow of estates used as a *headcount* rate — 408,532 decedents against roughly 3.09 million NCHS deaths — while the same module has priced the lock-in wedge off a **2.647%/yr** mortality-weighted rate since Wave 2, so it carried two death rates 8.3× apart. On the second of those the count is **3,384,194**, the $196.2B level is untouched, and a fixed per-donor exclusion bites 8.3× harder: **Option 51 20% → 35%, a registered regression**, the FY2025 Green Book row **33% → 27%**, the FY2022 row **18% → 2%**. That 2% is not accuracy — the count and the level come from the same ratio and only the count was authorised to move, and held against the module's own death-exit rate the level is 7.1× low, which points the other way. The plan's instruction to grade the rate by estate size was **refuted in sign before any code changed**: the wealthy are older, so a size-graded rate is *higher* at the top (2.84% against 2.65%) and takes the implied top count further from SOI's, not nearer.

**Waves A and B rewrote the tail, and the two rows that had been at the top of it left it entirely.** The four largest rows are now **Treasury's 39.6% top rate at 38.8%**, **CBO Option 51's gains at death at 35.5%** (20.3% before Wave C's decedent headcount landed as a registered regression) and the two hospital-insurance payroll options from CBO's 2020 volume at **34.6%** and **33.7%**. When Waves A and B closed, corporate margins (44.5%) and the since-withdrawn Medicare surcharge (31.8%) were on that list, and the two CBO Option 46 rows that had been the tier's first and third read **7.4%** and **-2.9%**. Getting them there took the two steps Wave 7 had *measured* and neither of which it built. First (PR #144) the generic base stopped being flat for ten years: every generic run had returned the same tax-year-2023 annual ten times, and it now carries the scored vintage's own nominal-GDP path, which took the two rows 49.8% → 34.1% and 37.4% → 17.9%. Then (PR #146) the AGI-stated rows started reading SOI's **AGI column** — the defect was a **unit mismatch**, selecting returns by an AGI class boundary and then subtracting the threshold from an average of *taxable* income — which took them to 7.4% and -2.9%. **The plan's own 9.1% / 1.0% endpoints were unreachable as written**: they had been attributed to a *preset* flag that cannot move a validation row, and the missing third step was the column.

**Neither lane took the flattering option, and both said so in advance.** PR #144 raised the tier mean 15.0% → **15.6%**, firing the plan's own falsification condition, because six rows had been under-predicting by *less* than a decade of the baseline's own growth is worth; the lane reported it and tuned nothing, and PR #146 then took the tier to **14.7%**, below where PR #144 found it. PR #146's column rule is likewise not the flattering one: it makes the AGI class's best-scoring row **five times worse** (Warren 5.2% → 24.8%, a registered regression) and it leaves three rows on the taxable column because their own sources say so — `medicare_surcharge_2pp`'s statutory base, wages plus net investment income, is **neither SOI column**. Moving those three anyway would read **17.8%** for the tier against the measured 14.7%, so holding them is also the lower number, and the *reason* is on the record where a document can overturn it.

**Corporate stopped being the largest in PR #121** and fell from 62%: the derived path had priced a percentage point on IRS SOI Table 11's published statutory base but aged it at a flat 4%/yr, so the base started right and grew wrong; it is now projected off CBO's own February 2024 corporate receipts path with a §6655 convolution, which took the row to 44.5% and the window-average marginal share from 90.8% of the vintage's own average base to **80.8%** — a point of rate can no longer be scored against more base than the baseline implies exists. What is left of that residual is not a defect the module can close from a published source: PR #120's memo transcribed 18 published corporate-rate estimates and found the spread is an **estimator** difference (JCT, not CBO, produces every *Options* corporate row) times a **scope** difference (Treasury's 28% row bundles a GILTI step), and on the comparable metric the record reads Tax Foundation 55.1%, JCT 55.9%, PWBM 64.4%, Treasury 79.5% — with this model above every published estimator. **Wave B ships that record on the app's own corporate surfaces** (PR #143): a headline corporate run now prints the four houses' scores converted to its own rate step and says where it sits among them. That surface also produced a measurement worth having — in `derived` mode the model lands **inside** the published span at the +7pp step every shipped preset uses and outside it at +1pp, where `reported` is outside at every step. **Wave F acted on it: `CORPORATE_APP_MODE` is now `derived`.** The decision rule was fixed before the lane implemented anything and required *both* metrics to favour `derived` — mean error over the three published corporate targets (**61.43%** against **62.75%**) and the +7pp estimator-span position (inside, against $47.27B outside and larger than all four houses) — with no tie-break and no re-weighting. Three things belong beside that default and the module docstring carries all three: `derived` wins the mean while **losing two rows of three**, and the row it wins is the only one whose *scope* matches what the factory builds; **neither mean is small**, so this is a choice between two wrong answers taken on a rule set in advance; and **nothing was retuned**, the fitted constant reading 1900.0 before and after. The lane's own headline mechanism — CBO's published loss-firm haircut — was **sourced and then refused on the merits**, because it adjusts a *rate* inside a user-cost expression while this module multiplies a base that already nets those losses; CBO itself divides the factor back out where the other input carries it, "to avoid double-counting". Two shipped corporate presets moved with the flip: **Biden Corporate 28% -\$1,397.2B → -\$1,310.9B** and **Trump Corporate 15% +\$1,491.8B → +\$1,562.8B**.

**The FY2022 Green Book capital-gains row is now scored on the ten fiscal years its own document covers** (PR #126): the target does not move, the *shape input* does, under the same supersede rule IIJA's `.v2` row used — and the offset turned out to be **28.7 of the row's 43.3 points, not the "about 17" this repository had been quoting**, because the old figure discounted only the rate channel and the death channel both grows and does not grow proportionally. Its control is the FY2025 row, same shape and module on its own window, whose offset is exactly zero. The same mechanism would take IIJA 18.2% → 0.3%; that number is published in the memo precisely so the decision not to take it is a visible choice rather than a silent one. Misses are kept, not tuned away, and each carries a documented structural cause. Three of the cases replicate laws that actually passed — the Social Security Fairness Act, the Fiscal Responsibility Act's discretionary caps and IIJA — always as *components* whose annual level or authorization schedule the CBO estimate itself states, never as a bill total no single shape can construct. Every case is **pre-registered** ([`fiscal_model/validation/preregistered.py`](fiscal_model/validation/preregistered.py)) *before* the commit that first scores it, and the tier is **CI-gated** (`--max-mean-error 15 --min-within-25pct 40`, re-derived after lane SSG by the workflow's own rule: ceiling `ceil(10.6 x 1.25) = 14` → **15**, down from 20; floor `40 - 1 = 39`, up from 38). Lane R3 had re-derived the pair *upward* to 25 / 34 when it grew the battery 22 → 44 — the one case the rule allows, "headroom for a new hard case" — and the pre-R3 15 / 19 pair was the 22-row battery. **A second, per-class gate runs beside it**, one ceiling for each of the eight classes above, derived from each case's own benchmark record rather than a hand-kept list — and it fails if the battery ever contains a class nobody gated. The live ceilings are AGI-inclusive surtax **7**, ordinary rate change **16** (12 until 2026-12-22; raised by the owner's decision when the Treasury row was re-priced, with the reason beside it in the workflow), capital gains **18**, corporate **11** (90 from R3, 51 after PR #173, 11 after the credit-factor lane, which is calibrated to Tax Foundation and PWBM), enacted-law spending **10**, discretionary spending **6**, payroll **24**, tax expenditure **9**. Treat uncalibrated custom rate policies as **directional, ±15-25%**.

One case left the battery in the provenance pass and two changed target. **Top rate to 45% was retired**: its -\$420B is in no TPC, CBO or JCT publication (TPC's full sitemap contains no 45%-ordinary-rate table at any date), so it is withdrawn rather than scored against a number nobody published — and the figure is gone from the app's score map too. **Biden capital gains was re-sourced** from an unsupported -\$456B to the FY2025 Green Book's actual combined row, -\$288.6B, with the shape corrected to that document's own definition (taxable income over \$1M; a \$5M per-donor exclusion for gains at death, not \$1M) — which moved its error from 79% to 142% before Wave 4's carve-outs brought it to 17% under and Wave 5's realizations projection to **31% over**. **Biden's top rate moved in Wave 4** from a rounded -\$252B to the Green Book's own printed row, **-\$245.9B** (\$245,924M, report p. 242), through the manifest's new-row supersede rule; nothing in the model reads the target, the prediction is the same -\$216.5B it was, and only the error column moved (14% → **12%**). **In December 2026 the same target was re-entered (`.v3`) with the law Treasury used.** Treasury scored a rate *level*, 39.6%, against early-2024 law, under which that rate returned by itself in 2026. The first run on those terms is **-\$150.6B, 39% low**; the row had read 1.3% off.

#### 2. Calibrated reference models — transparent reconstructions, not independent confirmation

Some rows of the scorecard say nothing about accuracy, because the calculator's amount came from an existing figure for the policy. There are **22** of them. They sit **8.2%** from the figures they are compared with on average, 19 of 22 within 15%, and that is **expected by construction**. They are useful as auditable, source-linked reconstructions of official scores, *not* as evidence the model would have predicted them cold.

- **Ten repeat published amounts:** three versions of extending the 2017 law, six of JCT's rows for the July 2025 law, and the investment tax on active owners' profits.
- **Six use an amount chosen for the figure they are compared with:** the 2021 child credit on 2021 law, the 2017 estate exemption, repeal of the individual AMT, repeal of the corporate AMT, a \$50,000 cap on employer health coverage, and gains at death above \$1 million.
- **Six more had their amount set from a figure for the policy, in most cases one that has since been replaced:** the ACA premium credits, the \$50 carbon tax, repeal of the clean-energy credits, the 28% limit on charitable deductions, and the FY2025 budget's foreign minimum tax and its whole foreign-income package.

Four of the 22 are compared with a figure that no document prints. The 18 others average 9.1%.

**A row's group follows its amount, not its target** (since 2026-12-24, [`planning/lanes/REVIEW_older_figures.md`](planning/lanes/REVIEW_older_figures.md)). A row belongs here whenever the calculator's amount, or most of it, was typed in or set by hand to reach an existing figure for the policy, the one in use today or an older one. Before that, a row left this group as soon as its target moved, although the amount behind it had not changed, and a few had never been put here. Twelve rows counted as tests that were not. Six of them are now worked out from data and stay with the reconstructions below. The other six moved here, which took the group from 16 rows at 4.1% to 22 at 8.2%. No amount was changed to close a gap. The history of every row that came or went is in [`docs/VALIDATION.md`](docs/VALIDATION.md), and the old figure of each of the **32** targets that have moved is in [`fiscal_model/validation/target_revisions.py`](fiscal_model/validation/target_revisions.py).

The calibrated tier also carries **55 module reconstructions nothing was fitted to**. Their score is worked out from tax data, published inputs or a published method, and then set beside an outside figure. By subject, with the average miss of each: ten tariffs (17.8%), six tax expenditures (25.3%), five corporate rate changes (25.2%), four credits (7.9%), four on foreign income (30.8%), the four temporary deductions of the 2025 law (48.3%), three changes to the Social Security taxable maximum (12.8%), three on capital gains rates (39.6%), three on IRS money (13.5%), three on drug prices (40.9%), two on the estate tax (12.0%), two on the AMT (54.7%), two other Social Security options (18.3%), two of JCT's rows for the July 2025 law (25.1%), and one each on the ACA premium credits (23.6%) and electric vehicles (25.3%). Together they miss by **25.3% mean / 20.6% median**, 21 of 55 within 15% — **and that figure must never be quoted on its own line.** It read 28.7% over 50 until the tariffs were scored with CBO's published method on 2026-12-27 ([`planning/lanes/REVIEW_tariffs_in_force.md`](planning/lanes/REVIEW_tariffs_in_force.md)). On the same 50 rows it reads 26.0%: four of the five older tariffs came closer to their published figures, and the reciprocal tariffs went from 10.3% to **54.0%** over. Five new rows on the tariffs in force took it to 25.3%. Four of those are within 10%, and ending the metals tariffs is **67.4%** over Tax Foundation. It had read 29.9% until the scores of the SALT deduction were worked out from who would itemize ([`planning/lanes/REVIEW_salt_method.md`](planning/lanes/REVIEW_salt_method.md)). Three of the four SALT rows went from about a third off to within 7% of their published figures. The fourth, beside the live page, went from 14.2% under Tax Foundation to **39.5% over** it, and most of that gap is unexplained. It had read 29.4% over 48 until earlier on 2026-12-26, when the four drug pages moved onto today's law and the drug method was compared with two CBO estimates for the first time ([`planning/lanes/REVIEW_drug_pages_todays_law.md`](planning/lanes/REVIEW_drug_pages_todays_law.md)). The 2022 law's own negotiation program comes out 3.7% under CBO's -\$98.5B, which is no proof, because CBO has since lowered the price cuts it expects. A \$35 insulin cap for private insurance comes out 80.1% under CBO's +\$7.3B. The tier had read 28.2% over 53 until the six rows named above moved out and six others were worked out on 2026-12-24 ([`planning/lanes/REVIEW_older_figures.md`](planning/lanes/REVIEW_older_figures.md)): repealing the SALT cap on the older law went from 1.1% to **31.0%** under Penn Wharton, ending the SALT deduction from 22.3% to 33.5%, ending the mortgage deduction from 30.2% to 33.4%, the FY2025 budget's childless credit from 9.5% to 8.7%, extending the 2017 child credit from 13.4% to 15.4%, and extending the 2017 AMT relief from 66.8% to 37.0%. Repealing the SALT cap on today's law was a new row that day, 14.2% under Tax Foundation. Earlier the same day the tier had fallen from 33.6% over 51 to 28.2% over 53. Most of that fall, 3.6 points, came from one comparison figure: the steel and aluminum tariff had been set beside -\$60B, which no document prints, and Tax Foundation's -\$123.9B took that row from 258.1% to 73.4% with no change in the calculator. About 1.4 points came from IRS money, which is now scored with CBO's published method (`planning/lanes/REVIEW_irs_funding.md`). Two of the 55 are still compared with a figure no document prints, and the 53 others miss by 25.4%. Wave D *withdrew* two targets from this tier, a 93.3% row and a 701.0% row, which on its own arithmetic buys **18 points of "improvement" for nothing**; `python scripts/run_validation_dashboard.py` therefore prints the same tier with both rows folded back at the error they carried on the day they were withdrawn — **38.4% over 57** — on the line beneath, so quoting the smaller number requires skipping a line. With the thirteen rows that stopped being tests put back at the error they last had, it reads 68 at 25.2%. It also prints finer sub-populations, which is why the tier must never be quoted as one number either way. What the withdrawal genuinely changed is that this tier's `model_estimate` target count went **2 → 0**, so no row it reports is now scored against this model's own output. **Wave C's 1.2pp rise is accuracy and the constant-population reading says so**: the same 39 rows sit in the tier either side, and all of the movement is the `Trade` sub-population going **34.2% → 43.6%** when PR #150 took retaliation out of a score measured against conventional targets. That was registered as worse in advance, `steel_tariff_25` carries the whole of the net (11.89% → **75.28%**, against a target that is untraceable and has been examined-and-left twice), and on the **four trade rows that have a document the mean improves 39.72% → 35.66%**. **Wave F then moved the tier again, on accuracy, by more than any wave before it**: the same 38 rows sit in it either side, so **37.5% → 42.3% is like-for-like**, the median and both within-counts are unchanged, and three quarters of the movement is `steel_tariff_25` alone going 75.3% → **258.1%** when its base moved from two whole HS chapters to CBO's own HS-10 Section 232 annex — against the same untraceable target, so **that number measures the base becoming the one the statute reaches and measures nothing about the score**, while the four documented trade rows move 35.66% → **36.16%**. The rest is the corporate default flipping to `derived`, which takes the FY2022 rate-only row 62.9% → **50.7%** and gives up `trump_corporate_15` 121.6% → 129.6%. **Wave B's 2.4pp fall, by contrast, was composition and its constant-population reading says so**: on the same 34 rows the new targets read **58.26%**, *worse*, and the whole 0.38pp of that is `trump_china_60`; the tier's mean fell only because the five arrivals average **36.42%**. The single honest number for what the new targets did to the model's measured error is that 0.38pp, against 2.42pp of composition. **Wave 7 is the first round in which this tier's mean moved on accuracy rather than composition, and the difference is worth stating.** The same 34 rows sit in it before and after, so **57.6% → 57.9% is like-for-like**, and all of the 0.33pp is `repeal_ptc` going 18.5% → **29.6%** when PR #131 replaced a fitted $83.0B/yr — which was the carried target run backwards through the engine's growth factor — with CBO/JCT publication 51298's own annual credit path, net of publication 60437's published 19.28% of offsetting effects. It is a registered regression, and the whole $326B of it decomposes into three published steps rather than a residual. The composition readings still stand behind that: on the **33 rows the tier held before PR #122** the mean is **57.4% / 29.9%**, and on the **31 it held before PR #119** it is **56.6% / 29.9%**. The whole of that 56.6% → 57.4% step is `trump_corporate_15` going 22.3% → **121.6%** when its target stopped being the model's own output and became the published PWBM/Tax Foundation range; the remaining 0.2pp is the new FY2022 corporate row arriving at 62.9%. Behind those, the Wave 4 readings still stand: on the **26 rows the tier held before Wave 4** the mean is **65.7% / 40.5% median**, *worse* than the 61.8% / 38.0% it read before; on the **14 sectoral rows the subset already held** it is **88.2%**, not 82.6%. The reason is named rather than smoothed: Wave 4's pharma rebuild (three federal Part D channels, a negotiation ladder fitted to all three published CMS cycles, a RAND coverage base) **took two rows further from their targets** — expanded negotiation 25.7% → **93.3%** and international reference pricing 646.2% → **701.0%** — because the lane's own ladder condemned an unsourced \$220B Part D gross-spending constant that the reference-pricing leg also reads, and the lane took the sourced \$281B and reported the miss rather than keeping a number that flattered it. The insulin row is unchanged at 39.0%. Each row carries a `known_limitations` note; none was retuned. The universal insulin cap scores **+\$7.0B** against CBO's own **+\$11.4B** (publication 57957) — a deficit *increase* on both sides — where the repository used to carry a -\$15B saving that pointed the other way and made the row read 146%. The P.L. 119-21 block was the sharpest of these until 2026-12-23: the old 2017-law module reproduced CBO's \$4.6T aggregate to **0.4%** and JCT's own provision rows to **35.8%**, because its single calibration factor was fitted to the aggregate and to no individual row. That is why the module now carries the published parts. **Wave 5 moved neither calibrated tier**: its three lanes all worked at the out-of-sample margin, no target was moved and no constant was retuned, so 0 of the 23 fitted rows and 0 of these 31 changed — a falsification test each lane registered in advance and passed. **PR #121 did the same at the corporate margin**, moving one out-of-sample row and 0 of the 21 fitted and 0 of the 33 reconstructions the tier then held.

**Where the targets come from.** The provenance pass opened the primary documents rather than inspecting the citations, and **Wave 4 finished the job it started**. By provenance the **79** calibrated targets are now **64 `line_item` / 8 `line_item_differs` / 5 `secondhand` / 2 `model_estimate`**, where before Wave 4 they were 19 / 13 / 15 / 7 and before Wave B 30 / 7 / 12 / 6. **Wave B met one of the plan's two provenance criteria and came one row short of the other**: `model_estimate` 6 → 4 (target ≤ 4) and `secondhand` 12 → **7** (target ≤ 6), the seventh being a locked-holdout id with nothing to move to. The second was met on 2026-12-23, when eliminating the Social Security taxable maximum moved onto CBO's own score of it. **Thirteen targets moved onto their documents in Wave 4 and none of the eight rows that still disagree is an open question**: four are range revisions carrying an in-range anchor (Pillar Two, reciprocal tariffs, Trump corporate 15%, mortgage repeal) and four are **scope** verdicts, where the figure is the printed one and the reform is broader than what the calculator scores (the 28% corporate rate, the 2021 estate bill, the Senate's 2022 insulin bill and Tax Foundation's total for the tariffs in force). **Five** other rows carry an **examined-and-left** verdict (`EXAMINED_NOT_REVISED`): the documents were opened and the old figure was kept, in most cases because none of them scores the same design. **Thirty-two targets have been moved** — not edited, but superseded through the Tier-2 revision ledger, which keeps the old figure on the record as a `superseded_by` row. The first three: the universal insulin cap from -\$15B to CBO 57957's **+\$11.4B** (a \$35 cost-sharing cap *adds* to the deficit), TCJA AMT relief from \$450B to CRS R48286's **\$1,357.1B** (a five-year cost sitting in a ten-year column), and Pillar Two adoption from a -\$80B point to JCT JCX-22-23's **published range [-\$102.6B, +\$56.5B]**, inside which the model's -\$61.2B sits at distance \$0.0B — so its 23.5% against -\$80B is a distance from an editorial midpoint, not a measurement of accuracy. Wave 4 moved twelve more, ten of them a rounded headline standing in for a printed row (the SALT deduction to CBO Option 49's **-\$1,621.0B**, the SALT cap to PWBM Table 3's **+\$1,169.0B**, GILTI reform to **-\$373.9B**, FDII repeal to the Green Book's gross **-\$158.0B**, the international package to **-\$632.2B**, childless EITC to **+\$162.6B**, IRA enforcement to CBO 58390's **-\$180.4B** in place of a figure CBO had *withdrawn*, EV credits to **-\$182.3B**, enhanced PTC to **+\$335.0B**, the universal tariff to Tax Foundation FF861's **-\$2,171.1B**), and two that were a different kind of error: the auto tariff's -\$100B was a **per-year** claim in a ten-year column (now Tax Foundation's -\$386.2B), and the reciprocal-tariff target was **Tax Foundation's dynamic score sitting in a conventional column** — a *tier* error no rescaling would have found, now the range **[-\$1,800B, -\$1,400B]** on which CRFB, Tax Foundation and Yale disagree by 29%. **Six of the thirteen got worse**, which is the shape a correct provenance pass has: if every revision improved its row, the documents would look chosen to fit. **Wave B (PR #145) moved the six most recent and five of the six make their row worse**, which is the shape a correct provenance pass has: the \$250,000 Social Security donut from -\$2,700B to CBO Option 62 alternative 2's **-\$1,426.8B** (same design, this repository's own window, 47% below the carried figure — 0.0% → **89.2%**, and the 0.0% it replaced was `payroll.py`'s own comment, `2_177.0  # 270 / 0.124`); TCJA rates-only from \$3,185B to CRS R48286's **\$2,158.7B** (2.2% → **44.3%**, out of a table this repository already reads another target from); the 60% China tariff to CRFB's **-\$650B**; estate repeal to Tax Foundation *Options 3.0*'s **+\$407.2B**; the mortgage deduction to the **range [-\$495.0B, -\$367.9B]**; and IRA credit repeal to **-\$851B**, whose old 0.0% was arithmetic — the module's annual *was* the target. **The sharpest result of that pass is a refusal the mechanism made rather than the author**: a Tax Foundation figure for cap elimination is -\$3,200.0B *to the digit the carried target states*, so the ledger rejected it — "a revision that restates the old target is noise" — and rightly, since the module's constant is documented as a window-average of that very figure. **CBO closed that one on 10 December 2026.** Option 49 of its new *Options* volume scores the design at **-\$1,893.3B** over FY2027–2036, 41% below the carried figure, and the 90 percent maximum moved from -\$800B, which is CBO's 2018 score rounded, to CBO's December 2024 **-\$727.6B**. Neither constant was refitted. Both are gone, and the calculator now reads -\$2,100.1B and -\$804.1B on those windows. **Two more moved on 2026-12-23.** The \$50 carbon tax went from -\$1,700B, the climate module's own calibration, to Tax Foundation's **-\$1,877.0B** over 2020–2029, and the investment tax on active owners from a rounded 2021 estimate, -\$250B, to CBO's December 2026 **-\$342.2B**, which the calculator repeats year by year. **Two more moved on 2026-12-24.** The 25% steel and aluminum tariff went from -\$60B to Tax Foundation's **-\$123.9B** of March 2025, and the child credit extension from +\$600B to the Tax Policy Center's **+\$692.8B** of May 2025. This repository had said that nobody had scored either policy. The tariff figure comes from a copy of a page that has since been rewritten, and it may be a misprint: about \$143B would fit the rest of its list. **Two rows on IRS money moved the same day.** The one for the 2022 law had set the calculator's figure after the \$80B cost beside CBO's -\$180.4B, which is the extra tax alone. It is now compared with CBO's figure after the cost, **-\$100.8B**. The other went from -\$340B, which no document prints, to the President's 2025 budget, **-\$236.7B** after its cost.

**Five rows still could not be traced at all**, down from twelve, and **the seven that left did so by finding a document, never by deciding a model estimate was good enough**. Three of the findings are worth carrying: the claim that *"OCACT publishes no ten-year dollar amount for any payroll provision"* was **too strong and this repository had been making it** (an OCACT letter of July 2023 prints \$3,035.1B — for a \$400,000 donut, so not a line item for either row, but the claim needed narrowing); `eliminate_mortgage`'s two-and-a-half-fold spread was **the standard deduction, not the simulator** (Yale's \$1.2T is scored pre-P.L. 119-21, where the itemising population roughly doubles); and `cap_employer_health`'s -\$450B is most likely **a real published figure for a cap a third the size, a decade early** — CBO's 2008 *Budget Options* Option 9, JCT-scored at \$452.1B for a \$17,280/yr cap against this benchmark's stated \$50,000 — with the difference that there is nothing to move it *to*. (The site's page now scores limits that CBO priced in December 2026, in a row of its own, and no page uses the \$50,000 cap.) The remaining **2 are the withdrawn pharma targets below** and are excluded from every count. The published-benchmark count across both tiers is **115 of 123**. It read 112 of 114 until 2026-12-24, because every row counted unless its figure was the calculator's own. A row now counts only when its source record shows a document that prints the figure for the policy (`fiscal_model/validation/published_figures.py`). The eight that do not count stay in the averages, every report prints a second average without them, and the five that have a page give the closest published figures there instead of a gap. **Both halves of that pair fell by four in Wave E and it is the same four rows** — the out-of-sample retirements — so 77/81 → 73/77 was a battery losing four unsourced cases, not four documents going missing. Every remaining `secondhand` row is in the calibrated tier and each still needs the same per-target judgement.

**The `retire` state was applied for the first time in Wave D, and the arithmetic it was built around is why it is safe.** Withdrawing the two pharma rows takes 93.3% and 701.0% out of the reconstruction tier and buys **18 points of "improvement" by deletion**, which the plan forbids — so a retired row keeps its scorecard entry and its model figure, and can leave the tier mean **only alongside a second reading** with the withdrawn rows folded back at the error they carried, printed by both reports on adjacent lines. The two withdrawn are `expand_drug_negotiation` (-\$500B, the repository's own extrapolation from a figure that was never a negotiation score but CBO's total for a whole title) and `international_reference_pricing` (-\$100B, derived from a **RAND price index**, which is a price statistic and not a budget score). `test_nothing_is_retired_yet` was inverted into a test that pins the retired set in both directions. `eliminate_step_up` is named as a further candidate and not acted on; no page uses it any more. `carbon_tax_50` was the other, until its target found a document on 2026-12-23. See [`docs/VALIDATION_NOTES.md`](docs/VALIDATION_NOTES.md) §7 and §8.

| Policy (calibrated) | Official | Model | Error | Tier |
|--------|---------:|------:|------:|------|
| 2017 law, full extension | \$3,423B | \$3,416B | 0.2% | carries the published amounts |
| Corporate rate to 28%, today's law | -\$1,410B | -\$959B | **32.0%** | reconstruction, from CBO's receipts |
| Corporate rate to 15%, today's law | \$1,105B | \$932B | **15.6%** | reconstruction, from CBO's receipts |
| Repeal Corporate AMT | \$220B | \$220B | 0.0% | fitted |
| Cap Employer Health at \$50,000 | -\$450B | -\$450B | 0.1% | fitted; no page uses it |
| Limit the employer health exclusion, today's law | -\$826B | -\$656B | **20.6%** | reconstruction, from what the exclusion costs |
| Gains taxed at death, no exemption | -\$758B | -\$392B | **48.3%** | reconstruction, from the wealth of people who die |
| Repeal the SALT cap, today's law | \$916B | \$1,279B | **39.5%** | reconstruction, from who would itemize |
| SS Donut Hole \$250K | -\$1,427B | -\$1,671B | **17.1%** | reconstruction, from SSA's wage distribution |
| 2025 law, AMT relief | \$1,363B | \$695B | **49.0%** | reconstruction |
| 2021 child credit restored, today's law | \$553B | \$581B | **5.0%** | reconstruction, family by family |
| 2021 credit for workers without children, today's law | \$143B | \$147B | **2.5%** | reconstruction, family by family |
| 2021 estate bill (JCT) | -\$430B | -\$331B | **22.9%** | reconstruction, from CBO's receipts |
| Repeal individual AMT, today's law | \$271B | \$75B | **72.5%** | reconstruction, from CBO's projection |

**The misses are the information here.** A row that is fitted to a published figure, or carries it, prints something near 0% whatever the calculator is worth. The Social Security row printed 0.0% while its annual was the target divided by ten, and 17.1% once it was priced from wage records.

See [`docs/VALIDATION.md`](docs/VALIDATION.md) for the full matrix and [`fiscal_model/validation/holdout.py`](fiscal_model/validation/holdout.py) for the locked regression protocol.

**Who pays.** Each split by income has a source. Most run two laws over the household file (`fiscal_model/microsim/`). Extending the whole 2017 law shows the Treasury's published table, and a corporate rate change the Joint Committee on Taxation's. Payroll taxes, the investment tax and single deductions are shared out by IRS income class. A proposal with none of these has no table, and its page says why.

The household calculation is compared with four published tables:

| Tax change | Published table | Average gap (share points) | Largest gap |
|---|---|--:|---|
| End the \$10,000 SALT cap | JCT, JCX-35-19 | **6.9** | −23.4, \$1 million and over |
| The 2017 law's tax rates | JCT, JCX-10-19 | **0.9** | −4.6, \$1 million and over |
| The 2017 law's child tax credit | JCT, JCX-10-19 | **1.7** | +7.8, \$100,000 to \$200,000 |
| The American Rescue Plan's payments and credits | Tax Policy Center, T21-0039 | **3.3** | −4.8, highest fifth |

`python scripts/distribution_tests.py` prints every group, and `GET /benchmarks` serves them. Until 2026-12-23 this section listed seven tables with gaps of 0.00 to 5.65 points. Six of the seven were not what they cited, so those figures are withdrawn (`ERR-2026-012`). See [`docs/VALIDATION.md`](docs/VALIDATION.md#distributional-validation).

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
- `GET /benchmarks` lists the four published "Who pays" tables with the published and calculated share of every group, and a flattened `issues` list if any needs improvement.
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

# The dynamic view the app, the API and Ask report (FRB/US-Lite), beside the
# conventional score rather than in place of it.
from fiscal_model.dynamic_view import run_dynamic_view

view, _macro = run_dynamic_view(policy, result)
print(f"Revenue feedback: ${view.feedback:,.0f}B, debt service: ${view.debt_service:,.0f}B")
print(f"Dynamic total: ${view.dynamic_total:,.0f}B")
```

`score_policy(dynamic=True)` runs an older engine, `EconomicModel`, which gives a different answer and which no surface reports ([how the two compare](docs/METHODOLOGY.md#two-dynamic-engines-and-which-surface-reads-which)).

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
Policy Definition → Static Scoring → Behavioral Offset (ETI) → Dynamic Feedback (FRB/US)
                         ↓                    ↓                        ↓
                   ΔRate × Base         -ETI × w × static        GDP × marginal rate
```

### Module structure

| Module | Purpose |
|--------|---------|
| `scoring.py` | Public scoring facade re-exporting `scoring_engine.py` and `scoring_result.py` |
| `policies.py` | Public policy facade re-exporting `policies_core.py` and `policies_factory.py` |
| `baseline.py` | CBO 10-year budget projections |
| `dynamic_view.py` | The dynamic view that the website, the API and Ask report |
| `economics.py` | The library's older dynamic engine, which no surface reports |
| `distribution.py` | Public distribution facade over core, grouping, effects, engine, and reporting modules |
| `trade.py`, `tariff_model.py` | Tariffs as proposals, and the method that prices them good by good (CBO's), average cost per household, retaliation |
| `foreign_income.py` | Foreign profits and export income of American companies, from what today's two deductions cost |
| `international.py` | The rules before 2026 (GILTI, FDII, Pillar Two, UTPR), for two archived proposals and four older comparisons |
| `enforcement.py` | Money for the IRS and the tax it brings in, with the method CBO published in February 2024 |
| `pharma.py` | Drug pricing, Medicare negotiation |
| `corporate.py` | Corporate rate, pass-through, book minimum |
| `tcja.py` | TCJA extension with component breakdown |
| `credits.py` | CTC, EITC with phase-in/out |
| `estate.py` | Estate tax with exemption modeling |
| `payroll.py` | SS cap, donut hole, NIIT |
| `amt.py` | Individual and corporate AMT |
| `ptc.py` | ACA premium tax credits |
| `tax_expenditures.py` | Public tax-expenditure facade over core tables and policy factories |
| `employer_health_limit.py` | A limit on the income tax exclusion for employer health insurance, from what the exclusion costs |
| `models/macro_adapter.py` | Public macro adapter facade over FRB/US, simple multiplier, and scenario-conversion modules |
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
- **Census Bureau** — The household survey (CPS ASEC, March 2024) behind the "Who pays" tables and the credits, matched to IRS totals for 2023
- **Social Security Administration** — Workers by wage level, for proposals on the taxable maximum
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
| Capital gains elasticity | 0.72 persistent / 1.20 transitory, semi-log on the tax rate at a 22% reference | Dowd, McClelland & Muthitacharoen (2015); CRS R48562 |
| Profit shifting: corporate profits lost per point of tax rate | 0.8% | Heckemeyer & Overesch (2017) |
| Dynamic view: spending / tax multiplier | 1.4 / 0.7 in year 1, decay 0.75/year | Calibrated to FRB/US (`FRBUSAdapterLite`) |
| Dynamic view: unemployment | 0.5 points lower per 1% of added demand | A round figure. Ball, Leigh & Loungani (2017) find about 0.4 |
| Marginal revenue rate | 0.25 | CBO |
| Corporate tax, who bears it | Published shares by income class, 2031 | JCT memorandum, August 3, 2021 |

The dynamic view is a small set of formulas calibrated to the Federal Reserve's FRB/US model (`FRBUSAdapterLite`). It nets the interest on the changed debt against the revenue feedback and is reported beside the conventional score, which stays the headline. The website, the API and the Ask assistant run the same code (`fiscal_model/dynamic_view.py`). The Streamlit app also offers a simple Keynesian multiplier under ⚙. The library's older `EconomicModel` is a different model that no surface reports; [METHODOLOGY](docs/METHODOLOGY.md#two-dynamic-engines-and-which-surface-reads-which) compares the two.

The **Multi-Model Comparison** pilot (Scoring Models tab) runs the same preset through **CBO-Style** and **TPC-Microsim** when the policy maps to microsim reforms (income-tax rates, CTC, EITC, SALT, AMT exemption). Specialized families such as corporate, OASDI payroll, and estate still score on CBO-Style; TPC reports **not representable** instead of inventing agreement. See `fiscal_model.models.capabilities`.

### Parameter sensitivity

How people respond is the least certain part of a score. Each row changes one assumption and leaves the rest alone. The figures are ten-year effects on the deficit for fiscal 2026-2035, and the middle column is what the calculator uses.

| Assumption | Proposal | Weaker response | Used | Stronger response |
|---|---|---:|---:|---:|
| Elasticity of taxable income: 0.12, 0.25, 0.40 | Top rate raised to 39.6% above \$400,000 | -\$487B | -\$418B | -\$339B |
| Response of capital gains: 0.50, 0.72, 1.00 | 2 points more on all long-term gains and qualified dividends | -\$171B | -\$98B | -\$7B |
| Profit shifting: 0.4, 0.8, 1.2 | Corporate rate raised to 28% | -\$1,029B | -\$900B | -\$770B |

The range for taxable income is the one in Saez, Slemrod and Giertz (2012). The other two ranges are illustrations. [Tailor](https://fiscal.lwilsesamson.com/tailor) lets you change the first two for a proposal of your own. `tests/test_readme.py` recomputes the table.

### When to use this model

- **Directional policy analysis** — Order-of-magnitude estimates for comparing proposals
- **Teaching fiscal policy** — Classroom mode with 8 structured assignments
- **Rapid prototyping** — Quickly score new proposals before detailed CBO/JCT analysis

### When NOT to use this model

- **Official scoring** — Use CBO/JCT for legislative budget estimates
- **Precise distributional analysis** — The default is a return-level CPS microsimulation whose top tail is synthetic: SOI-cell records drawn to match IRS SOI 2023 returns and AGI by class and filing status, which fixes coverage but not individual-level representation at the very top, and a policy with no microsim mapping falls back to IRS bracket aggregates with no household layer
- **State-level precision** — Ten states only, with local taxes, state credits and many state rules left out
- **Complex dynamic effects** — Reduced-form FRB/US multipliers, not structural general equilibrium

### Known limitations

1. **CPS-based microsim, with known top-income undercount** — Distributional analysis now defaults to a return-level CPS ASEC microsimulation (ordinary/preferential rates, real SALT modeling, refundable credits). CPS ASEC undercounts top incomes and capital gains, so since R6c the default population replaces the CPS top tail with SOI-cell records and rakes every weight to IRS SOI 2023 cells by AGI class and filing status. Against SOI 2023 it carries **100% of returns but 101% of AGI** (the extra point is the \$0-\$15K class, whose SOI target nets out negative AGI), where the raw CPS file carries 119% and 81%, 37% of the \$1M-\$10M class's AGI and none above \$10M (`python scripts/run_validation_dashboard.py --calibrate-cells` prints both). The synthetic top records carry SOI-aggregate income composition, so the very top of the distribution is still approximate; SALT and other itemized deductions are imputed from IRS SOI Table 2.1's ratios by AGI class, scaled by state, rather than reported
2. **Simplified corporate pass-through** — Pass-through income not fully modeled
3. **State modeling approximate** — Ten states only. The rate curves are for one single filer with wages, and local taxes and state credits are left out
4. **Reduced-form dynamic scoring** — Multipliers calibrated to FRB/US. The dynamic view has not been checked against any published dynamic score
5. **Aging source data** — Individual returns are for tax year 2023, corporate returns and deductions by state for 2022. Scores grow them with CBO's projections
6. **Distributional tests are still narrow** — Four published tables, with average gaps of 0.9 to 6.9 share points. The SALT cap is the weak one: the household file has far too many itemizers. Payroll taxes, the investment tax on business income and single deductions are shared out by IRS income class and have not been compared with a published table

### Data freshness

| Source | Vintage | Update cadence |
|--------|---------|----------------|
| IRS Statistics of Income | 2023 for individual returns, 2022 for corporate returns and for deductions by state | Once a year, after the IRS release |
| Household survey (CPS ASEC) | March 2024, incomes of 2023 | By hand |
| Social Security wage statistics | 2025 | Once a year |
| CBO Baseline | February 2026 (publication 61882, transcribed from `US-CBO/cbo-data`) | When CBO publishes a new projection ([steps](docs/BASELINE_ROLLOVER.md)) |
| FRED macro data | Live / cached / bundled seed | Daily when API key is set; bundled seed covers offline smoke/readiness paths and warns after 120 days |
| congress.gov, for the bills on the tracker's list | The last night it answered; an older reading carries its date | Every night (`.github/workflows/update-bills.yml`) |

### Manuscript readiness

For a citation-grade roadmap focused on manuscript quality rather than just app polish, see [planning/MANUSCRIPT_95_PLUS.md](planning/MANUSCRIPT_95_PLUS.md).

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
ruff check fiscal_model/ tests/ app.py api.py app_pages/ components/ classroom_app.py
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
│   ├── models/               # Dynamic models (FRB/US), OLG model, state taxes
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
- [`docs/VALIDATION.md`](docs/VALIDATION.md) — full benchmark matrix against published agency and think-tank scores
- [`docs/VALIDATION_NOTES.md`](docs/VALIDATION_NOTES.md) — root-cause analysis for high-error outliers
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — Streamlit Cloud + custom deployment notes
- [`docs/CHANGELOG.md`](docs/CHANGELOG.md) — material changes to features and the API

---

## Contributing

Contributions welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup instructions and guidelines.

The weakest parts of the calculator are where help would matter most:

- **The household file** — it has about five times as many itemizers as CBO counts, and it leaves out business, rental and pension income
- **The state and local tax deduction** — on today's law, ending the cap comes out about 40% above Tax Foundation's estimate, and most of that gap is unexplained
- **Tariffs** — the ones on patented drugs and certain chips have no public list of goods to price, and no tariff has a "Who pays" table
- **Published figures for tax cuts** — none of the 44 option checks is a tax cut

Please open an issue first to discuss significant changes.

---

## References

1. Saez, Slemrod & Giertz (2012). "The Elasticity of Taxable Income." *JEL*, 50(1).
2. Auerbach & Gorodnichenko (2012). "Measuring Output Responses to Fiscal Policy." *AEJ: EP*, 4(2).
3. Christiano, Eichenbaum & Rebelo (2011). "When Is the Spending Multiplier Large?" *JPE*, 119(1).
4. CBO (2026). "The Budget and Economic Outlook: 2026 to 2036."
5. Treasury (2024). "General Explanations of the Administration's FY2025 Revenue Proposals."
6. Yale Budget Lab. [Dynamic Scoring Using FRB/US](https://budgetlab.yale.edu/research/dynamic-scoring-using-frbus-macroeconomic-model).
7. Auerbach & Kotlikoff (1987). *Dynamic Fiscal Policy*. Cambridge University Press.

---

## Citing

Cite a single figure with the "Cite as" line on its page, and a set of figures with its frozen snapshot id (see [fiscal.lwilsesamson.com/data](https://fiscal.lwilsesamson.com/data)). For the calculator as a whole, GitHub's "Cite this repository" reads [`CITATION.cff`](CITATION.cff). [`docs/DATA_RELEASES.md`](docs/DATA_RELEASES.md) explains how a release is cut and archived on Zenodo with a DOI.

## License

[MIT](LICENSE)
