# Scoring Methodology

> How the Fiscal Policy Calculator estimates budget impacts

---

## Table of Contents

1. [Overview](#overview)
2. [Static Scoring](#static-scoring)
3. [Behavioral Response](#behavioral-response)
4. [When the Money Arrives](#when-the-money-arrives)
5. [Dynamic Scoring](#dynamic-scoring)
6. [Distributional Analysis](#distributional-analysis)
7. [Microsimulation Engine](#microsimulation-engine)
8. [Corporate Tax](#corporate-tax)
9. [International Tax](#international-tax)
10. [Estate Tax](#estate-tax)
11. [Payroll Tax and Social Security](#payroll-tax-and-social-security)
12. [Alternative Minimum Tax](#alternative-minimum-tax)
13. [Tax Credits](#tax-credits)
14. [Tax Expenditures](#tax-expenditures)
15. [Premium Tax Credits (ACA)](#premium-tax-credits-aca)
16. [TCJA Extension](#tcja-extension)
17. [Tariff and Trade Policy](#tariff-and-trade-policy)
18. [IRS Enforcement](#irs-enforcement)
19. [Drug Pricing and Pharmaceutical Policy](#drug-pricing-and-pharmaceutical-policy)
20. [State-Level Modeling](#state-level-modeling)
21. [Overlapping Generations Model](#overlapping-generations-model)
22. [Spending Proposals](#spending-proposals)
23. [Uncertainty Analysis](#uncertainty-analysis)
24. [Comparison to Official Methods](#comparison-to-official-methods)
25. [Validation Results](#validation-results)
26. [References](#references)
27. [Appendix: Parameter Defaults](#appendix-parameter-defaults)

---

## Overview

The Fiscal Policy Calculator uses a **three-stage approach** consistent with Congressional Budget Office (CBO) methodology:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Static Score   │ ──▶ │   Behavioral    │ ──▶ │    Dynamic      │
│                 │     │   Adjustment    │     │   Feedback      │
│ Direct revenue  │     │ ETI response    │     │ GDP/employment  │
│ effect of rate  │     │ to tax changes  │     │ feedback        │
│ changes         │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │                       │
        ▼                       ▼                       ▼
   $X billion              $X × (1-ETI×w)          + revenue feedback
```

`w` says how much of the elasticity a rate change picks up. For a change in income
tax rates it runs from about 0.17 to 1.0 and is worked out from the statutory
schedule and IRS data. Other kinds of policy have response rules of their own (see
[Behavioral Response](#behavioral-response)).

### Key Principles

1. **Current Law Baseline**: an estimate is a change from current law, as CBO's February 2026 projection has it. Two groups of proposals are exceptions, and each page names the law it starts from: the five older tariff proposals, which are archived, are a change from the tariffs of 2024, and the other archived proposals start from the law they were written against
2. **10-Year Budget Window**: the app scores **FY2026–FY2035**, the first ten years of the CBO February 2026 baseline — `fiscal_model.baseline.APP_DEFAULT_START_YEAR`, which every app surface and the public API route through. Which projection that is, and so which ten years, is one setting in `fiscal_model/edition.py` ([what happens when CBO publishes a new one](BASELINE_ROLLOVER.md)). The **validation suite keeps its own window**, `DEFAULT_VALIDATION_START_YEAR = 2025`, because most published estimates it is compared with cover FY2025–FY2034, JCT's window for the P.L. 119-21 line items among them (see [VALIDATION.md](VALIDATION.md), “Scoring window”). A row whose document covers other years should be run on those years, and most are. Seventeen still are not, so every row records the ten years it was run on (`ScorecardEntry.scored_window`) and the projection it started from (`scored_baseline`), and the pages name both where they differ. A row keeps its projection when CBO publishes a new one. The library defaults (`FiscalPolicyScorer`, `Policy.start_year`) stay at 2025 for the same reason. Inputs are **tax-year** (calendar-year) SOI aggregates and outputs are fiscal-year totals. The last step of a score counts the money in the fiscal years it arrives in ([When the Money Arrives](#when-the-money-arrives))
3. **Conventional Scoring**: Behavioral but not macroeconomic by default
4. **Dynamic Scoring**: Optional economic feedback, worked out from responses that CBO has published
5. **Three kinds of check, never averaged together**: comparisons where the calculator's amount was set from an existing figure for the policy, which test nothing; comparisons where it was worked out from data; and 45 option checks, each registered before it was first scored. The blind tests are reported apart from all three. See [Validation Results](#validation-results)

The [README](../README.md) lists the proposals on the website by policy area.

### The baseline is CBO's own table

Since PR #159 every vintage's **economic** path and two of three **budget** paths
are transcribed from CBO's own published tables in
[`US-CBO/cbo-data`](https://github.com/US-CBO/cbo-data) @ `284a9566`, pinned by
commit and verified by **SHA-256 per file**, cross-checked against
`US-CBO/budgetary-feedback-model`. The route is recorded rather than assumed:
`cbo.gov` returns HTTP 403 to this environment and the Wayback Machine holds no
snapshot of the relevant workbooks, while `github.com/US-CBO` is not blocked and
publishes the same tables as machine-readable CSV under a public-domain
dedication. Both CBO repositories count as "CBO's own table" for the `sourced`
grade, `cbo-data` preferred.

`VINTAGE_SOURCING` is **computed from what the transcription actually contains,
per line**, rather than asserted for a whole vintage — which matters, because all
three vintages had previously been graded `sourced` and the grade was **false for
two of them**. Two errors it was hiding are worth naming. First,
`real_gdp_growth + inflation` **is not nominal GDP growth and never was**: the
reconstruction added a real rate to a *PCE* price index, where CBO publishes
`gdp_pct_change`, the nominal path itself. Second, the February 2026 block's
ten-year Treasury note **fell** 4.5% → 3.9% where CBO's own table **rises** 4.10%
→ 4.38%, so a baseline whose interest-rate path pointed the wrong way was pricing
debt service the wrong way.

| vintage | economic | budget | ten-year deficit |
|---|---|---|--:|
| February 2024 | transcribed | **reconstructed** | $29,440.30B |
| January 2025 | transcribed | transcribed | $21,758.26B |
| **February 2026** (app default) | transcribed | transcribed | **$23,143.30B** |

**February 2024 keeps a reconstructed budget path** because `cbo-data`'s
`ten_year_budget` ships `2024-06`, `2025-01` and `2026-02` only, and June 2024 is
publication **60039**, *An Update to the Budget and Economic Outlook* — a
different document whose FY2025 deficit is $1,937.9B against the January 2025
edition's $1,865.3B. Borrowing it would have graded a vintage `transcribed`
against a document it does not name. **That vintage's debt/GDP ratio is therefore
a mixture and must not be quoted**: its GDP is CBO's and its debt is this module's
reconstruction.

The app's default February 2026 vintage is CBO publication **61882**, *The Budget
and Economic Outlook: 2026 to 2036*, through CBO's 51118 data release. It
reproduces that report's own printed headlines — **FY2026 −$1,852.7B**,
**FY2027–2036 −$24,406.0B** and **FY2036 −$3,115.4B** — and every *year*'s deficit
matches CBO's own `proj_deficit_total` to within $0.05B. The app quotes
**$23,143.3B** because it sums the same table over its own **FY2026–2035** window;
**CBO's headline ten-year window is FY2027–2036**, so the two figures are
different decades of one table rather than a disagreement.
`tests/test_cbo_baseline_transcription.py` pins all four.

The correction is a **growth rate** rather than a level, which is why it moved
eleven out-of-sample rows in both directions: CBO's own FY2023 → FY2025 nominal
growth is **10.70%** where the hand-entered February 2026 block assumed **8.99%**.
Ten rows moved through `_income_base_projection_factor`; an eleventh,
`cbo_opt56_employer_health_income_only`, moved through a baseline **assumption**
rather than a level, because the cap limit's chained-CPI proxy reads
`vintage_assumptions(vintage)["inflation"]`. **A baseline has two surfaces a score
can read.**

---

## Static Scoring

### Tax Rate Changes

A change of the ordinary income tax rates is worth its points times the income above the threshold:

```
ΔRevenue = ΔRate × Income_Above_Threshold
```

**Example**: 2.6 more points on income above $400,000 (37% → 39.6%), in tax year 2026
```python
rate_change = 0.026
threshold = 476_373          # $400,000 of 2023, which rises with incomes
returns_above = 2.91M        # have more ordinary taxable income than that
income_above = 2_013.3B      # only the part ABOVE the threshold

static_revenue = 0.026 × 2,013.3B = $52.3B
```

The score for fiscal 2026 to 2035 adds up the tax years, takes off the behavioral response, and counts the money in the fiscal years it arrives in.

Only income *above* the threshold is subject to the rate change. A filer earning $500K with a $400K threshold has only $100K of marginal income affected.

### The Income Above a Threshold

CBO publishes how much ordinary income each of the seven tax brackets holds in each year (*Revenue
Projections, by Category*, "Taxable Ordinary Income by Bracket"). Long-term capital gains and
qualified dividends have rates of their own and are not in it. One more point on a whole bracket is
therefore worth one percent of an amount that CBO prints. `fiscal_model/rate_base.py` reads the
amounts of the projection that a run is scored on.

A threshold inside a bracket also needs to know how the income of that bracket is spread. That comes
from the IRS's returns of 2023, sorted by taxable income and taken to each year with CBO's incomes and
its number of returns. They are the returns behind the
[minimum tax](#what-the-alternative-minimum-tax-takes-back). The income they have in each bracket is
multiplied by one factor, so that it adds up to CBO's:

```
income above L = Σ over the brackets k of  factor_k × Σ over the returns of
                 max(0, min(income, top of k) − max(L, floor of k))
```

| Bracket | 10% | 12% | 22% | 24% | 32% | 35% | 37% | All |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| CBO's income in 2026, billions | 2,108 | 4,142 | 2,337 | 1,357 | 352 | 563 | 1,542 | 12,400 |
| Its growth from 2023 to 2035 | 52% | 57% | 67% | 93% | 104% | 112% | 91% | 69% |
| Factor for 2023 | 1.00 | 0.99 | 0.97 | 0.96 | 0.96 | 0.96 | 1.08 | 0.99 |
| Factor for 2026 | 0.97 | 0.92 | 0.87 | 0.92 | 0.93 | 0.96 | 1.04 | 0.93 |
| Factor for 2035 | 0.99 | 0.95 | 0.90 | 0.97 | 0.99 | 1.06 | 1.11 | 0.98 |

The returns are of 2023, and for that year they come close to CBO without any factor. The factors of
2025 to 2028 are lower mostly because these returns leave out what the 2025 law lets older people and
people with tips, overtime or a new car deduct in those years. In 2026 the returns have $889 billion
more income than CBO and in 2029 $310 billion more, and CBO counts $432 billion of these deductions in
2026 and none in 2029.

**A typed threshold** is in 2023 dollars and rises with CBO's adjusted gross income per return, as the
incomes of the returns do, so about the same people stay above it. $400,000 is $476,373 in 2026 and
$616,725 in 2035. Held at $400,000, the 39.6% rate would raise about a quarter more over the ten years.
**A bracket of the law** starts where CBO's tax parameters (publication 53724) put it in each year. A
year that CBO's table does not have takes the nearest one, moved by the growth of incomes.

**What this replaced.** Until December 2026 the calculator chose returns by their adjusted gross
income, set their taxable income against the threshold, took out a fixed share for gains and dividends,
and let the rest grow at the one rate of all taxable income. The IRS's returns of 2023 have $1,605B of
ordinary income above $400,000 where that way counted $1,479B, and the income of the top brackets grows
faster than the total. The score of a 39.6% rate went from −$432.8B to −$513.5B
([plan and outcome](../planning/lanes/REVIEW_income_above_threshold.md)).

### The Base of a Surtax, in Three Parts

A surtax falls on all income, gains and dividends included, and CBO's amounts by bracket leave those
out. Its base is still read from the IRS's tables by class of income, and three separate questions
settle it: which kind of income the tables should supply, whether gains and dividends are in it, and
which year it stands for. The older app's payroll tax above a typed amount uses the same path.

**(1) Adjusted gross income or taxable income? (`income_measure`)**

SOI Table 1.1 sorts returns into classes of adjusted gross income (AGI) and prints
both total AGI and total taxable income for each class. A surtax selects
returns by class and is priced as
`Σ max(0, average income above the floor − T) × N`, so the average has to be the same
kind of income as the threshold `T`. `TaxPolicy.income_measure` says which:
`"taxable_income"`, the default, or `"agi"`.

A comparison reads the kind its source names, under one rule (`AGI_BASE_RULE` in
`fiscal_model/validation/core.py`). Five option checks read AGI because their text
does: both alternatives of CBO's Option 46 (publication 60557, report p. 56),
alternatives 3 and 4 of its Option 13 (publication 58164, report p. 72), and the
surcharge in the House's 2021 bill. The others read
taxable income, and a source that leaves the question open keeps taxable income, with
the doubt recorded on the row. On the website the Millionaires Surtax Act and the
3-point surtax above $2 million read AGI, and the other two surtaxes read taxable
income. For the Medicare surcharge
that is an approximation, because the tax it is modeled on falls on wages and net
investment income. AGI would add business profits, pensions and retirement
withdrawals to those, and taxable income subtracts deductions from them.

The choice matters most at low thresholds. The 125.3 million returns above $20,000
in 2023 average $92,658 of taxable income and $120,414 of AGI. With Option 46's
separate floors for joint and other returns, the AGI base is 1.41 times the taxable
one. Until September 2026 an AGI threshold was subtracted from an average of taxable
income.

**(2) With or without gains and dividends? (`ordinary_income_base`)**

Long-term capital gains and qualified dividends have tax rates of their own. A change
in the ordinary rates does not reach them, and it is priced on CBO's brackets, which leave
them out ([above](#the-income-above-a-threshold)). A surtax on all income does reach them,
and they are in its base. This switch says which of the two a change is.

The default is shared. `DEFAULT_ORDINARY_INCOME_BASE` in
`fiscal_model/policies_core.py` is `True`, and the `TaxPolicy` class, the older app's
Tailor, the API (and through it the website's Tailor), Build and Ask all read it. A
test fails if one of them types its own. For a surtax on all income, set
`ordinary_income_base=False`. `IncomeSurtaxPolicy`, the class for a surtax with several
steps or a later start, has it off. A comparison row says `CBOScore.agi_inclusive_base=True`,
the older app has a checkbox, and the website's Tailor has no such switch. People
answer a surtax in two ways, one for gains and one for other income
([Surtaxes on All Income](#surtaxes-on-all-income)). Until
September 2026 each surface set its own default, and a 2-point surtax above $400,000
read −$166.5B in Tailor and −$314.6B in Ask.
`python scripts/cold_holdout.py --ordinary-base` prices every income tax row both ways.

The two settings answer different questions. An AGI base already contains gains and
dividends, so taking them out of it would subtract income from a total that is defined
to include it. The constructor therefore refuses `income_measure="agi"` together with
`ordinary_income_base=True`.

**(3) Which year is the base? (CBO's own projection of it)**

SOI publishes a tax year and the app scores ten fiscal years, so a surtax's 2023 base is
carried to each scored year. It grows with CBO's own projection of the same quantity,
on the CBO edition the run is scored on: taxable income for a change stated on taxable
income, and AGI for one stated on AGI (`fiscal_model/cbo_income_detail.py`, read
through `income_base_ratio` in `fiscal_model/scoring_engine.py`). Over fiscal 2026 to
2035, on the February 2026 edition, the base averages 1.431 times its 2023 level on
taxable income and 1.438 times on AGI. A year the edition does not publish is linked to
the nearest published one with that edition's nominal GDP, and a baseline that carries
no such projection uses nominal GDP throughout.

Two things follow. Growing the whole amount above a threshold is the same as letting
the threshold rise with incomes, so a tax whose threshold stays fixed in dollars would
raise more than its score says. Where the source of a proposal says how the amount moves,
the score follows it
([below](#year-indexed-statutory-thresholds-threshold_indexation)). And a base that the caller supplies is never projected:
the model uses it as given.

Until September 2026 the generic path returned the same 2023 amount ten times. PR #144
then indexed it to nominal GDP, and in November 2026 PR #246 put CBO's projection of the
base in place of GDP. The two part ways where the law changes the base. On the February
2024 baseline, under which most of the 2017 law ends after 2025, taxable income averages
1.230 times its 2023 level over fiscal 2025 to 2034 and nominal GDP averages 1.305. On
the February 2026 baseline nominal GDP averages 1.396 over fiscal 2026 to 2035, below
taxable income's 1.431.

**What the steps were worth when they were added.** Option 46's first alternative went
from 49.8% under CBO to 34.1% with the growth and to 7.4% with the AGI average. The
second went from 37.4% under to 17.9% under, and then to 2.9% over. Later changes to the
growth path, to the behavioral response and to the timing have moved the two rows to 6.7% and
7.7% under.

**When the threshold falls inside an SOI income class.** SOI prints one row for everyone with income between $200,000 and $500,000: a count of returns and a total of income. To score a surtax above $400,000 the model has to say how many of those returns, and how much of that income, sit above it. It fits a Pareto curve to each class, bounded by the class's own floor and ceiling and chosen so that it reproduces the class's count and total, and reads both shares off the curve (`fiscal_model/data/class_density.py`). No constant is typed in. In the $200,000 to $500,000 class for 2023, 11.3% of returns lie above $400,000 and they hold 17.5% of the income, which puts their average at about $445,000.

Until December 2026 the model gave the part above the threshold the same share of returns and of income, a third of each, so people above $400,000 were scored at the whole class's average income of about $288,000. The result was that a tax starting at $400,000 raised *less* than the same tax starting at $500,000. A threshold that is itself a class boundary, such as $200,000, $500,000 or $1 million, was never affected.

#### Filing-status thresholds (`threshold_by_filing_status`)

Statutory income-tax boundaries are stated **per filing status**. CBO's Option
46 surtax applies "on AGI above **$20,000 for single filers and $40,000 for
joint filers**"; the 2025 24% bracket starts at **$206,700** for joint returns
and **$103,350** for everyone else; the FY2025 Green Book's top-rate proposal
prints **four** amounts. Until September 2026, `TaxPolicy.affected_income_threshold` was
a scalar and `IRSSOIData` read only Table 1.1, which carries no filing-status
dimension at all — so one status's floor was applied to all four populations.
At Option 46 alternative 1 that taxed 46.1M joint returns from $20,000 up where
JCT starts them at $40,000: **$839.8B of base, 9.2% of the whole**.

`TaxPolicy.threshold_by_filing_status` is an optional **partial** mapping over
the four SOI statuses; anything it does not name falls back to
`affected_income_threshold`, so `{"joint": 40_000}` against a $20,000 threshold
*is* the option's wording. Each return behind a change of the ordinary rates has a
filing status and is measured against its own amount. A surtax's split
base comes from `IRSSOIData.get_bracket_distribution_by_status`, which
takes only the **composition** from **SOI Table 1.2** (`scripts/build_filing_status_data.py`
transcribes it): each Table 1.1 AGI-class total times that status's share of the
class in Table 1.2. **Reading Table 1.2 wholesale would have been simpler and
wrong** — its taxable-income column is measured on *all* returns ($11,944.4B)
where Table 1.1's is measured on *taxable* returns ($11,625.3B), a **$319.2B**
gap concentrated below $50,000 that neither table mentions, so switching tables
would move every split score by 2.7% for a reason unrelated to filing status.
Apportioning makes the split exactly neutral at a uniform threshold, which is
the lane's own control and is asserted by test.

Where a source names only two statuses, `FILING_STATUS_THRESHOLD_RULE` (in
`fiscal_model/validation/core.py`) reads it the way IRC §1411(b) is written:
**joint returns take the joint amount; separate, head-of-household and single
returns take the single amount.** The rule was fixed in the lane doc before any
row was scored on a split base.

**Two cautions.** The single-threshold approximation was **not uniformly
generous**, though every note in this repository used to say so: the FY2025
Green Book's married-filing-separately floor of $225,000 is $175,000 *below* the
unmarried $400,000 the model applied, so that base had been **under**-counted.

The second is from the AGI column. A ratio measured on the *pooled*
base is not the ratio that applies to a split one. Marginal AGI over marginal
taxable income is **1.3820** at $20,000 and **1.3094** at $100,000 pooled, but
**1.4052** and **1.2535** inside the filing-status split — one higher and one
lower, because the joint floor is twice the single floor and joint returns are
a different share of the two populations. Sizing the AGI step with the pooled
ratios would have missed both Option 46 rows in opposite directions.

#### Year-indexed statutory thresholds (`threshold_indexation`)

A statutory bracket boundary is a function of the **year** as well as the filing
status, and until PR #165 the model held one fixed number. The row's own
limitation had said so since Phase B — *"the bracket boundary is filing-status
specific and moves in 2026 when the pre-2018 rate schedule returns; the model
holds one fixed threshold"* — and the second half stayed open because
`cbo_scores.py` recorded that the data did not exist: *a published post-2025 rate
table*. **It exists.** `US-CBO/cbo-data`'s
`data/budget/tax_parameters/annual_cy_{2024-06,2025-01,2026-02}.csv` (CBO
publication 53724) is 130–150 variables × CY2021–CY2036 across three vintages,
transcribed verbatim to
`fiscal_model/data_files/cbo_tax_parameters/cbo_tax_parameters.csv` (**5,531
rows**, SHA-256 pinned per file by `scripts/fetch_cbo_tax_parameters.py`) and read
through `fiscal_model/cbo_tax_parameters.py`.

**The 2026 reversion is not a uniform shift, which is why this needed the
filing-status split to exist first.** On the June 2024 vintage `tp_rate_2..7` go
12/22/24/32/35/37 → **15/25/28/33/35/39.6** in CY2026, and the fourth bracket's
floor moves **−3.5% for joint returns, +15.9% for single and +65.5% for
head-of-household**, because the pre-TCJA 28% bracket sits differently against
TCJA's 24% bracket in each status. A scalar cannot express that, and neither can a
scalar plus one joint amount.

`TaxPolicy.threshold_indexation` has four values, and writing it down is
half the value of the change, because the shipped behavior had been an unnamed
assumption:

| value | meaning | who gets it |
|---|---|---|
| `"income"` | the threshold rises with incomes, as the base does | **the default**: every proposal on the website except the Millionaires Surtax Act, every Tailor run, and every comparison on ordinary rates whose source states a dollar amount of its own |
| `"statutory"` | the boundary is read from CBO's schedule per year per filing status. For a surtax on AGI, that year's standard deduction and personal exemptions are added to it | the rows whose own sources describe a statutory ordinary-income bracket, and CBO's two surtaxes above the standard deduction (2022 volume, Option 13) |
| `"prices"` | the amount rises with CBO's chained consumer price index from the first year of the tax | CBO's two surtaxes above dollar amounts (2024 volume, Option 46) and the Budget Lab at Yale's |
| `"nominal"` | the amount stays the same in dollars | the Millionaires Surtax Act and the House's 2021 surcharge. The bill has no inflation adjustment, and no description of the surcharge that could be opened mentions one |

**For a surtax the unit conversion is not a choice.** The base projection already scales
aggregate marginal income above a fixed nominal threshold by an index `g(t)`,
which is arithmetically identical to indexing the threshold by `g(t)` too. So to
apply a **statutory** threshold `T(t)`, stated in year-`t` dollars, against a base
measured in SOI tax-year dollars:

```
base(t) = g(t) · Σ_status Σ_returns max(0, y_i − T_status(t) / g(t)) · n_i
```

where `g(t)` is the growth of the base from the SOI year to year `t`, described in part
(3) above. It is read from the scored edition's own projection and applied once.

**A surtax divides its threshold by income per return.** The growth `g(t)` has two parts,
more returns and more income on each, and only the second moves anybody across a threshold.
So a surtax's amount is divided by `g(t)` without CBO's growth in the number of returns
(`income_per_return_ratio`).

**A change of the ordinary rates needs no conversion.** Its returns are taken to the year being
scored, and the floors are compared with them in that year's dollars
([above](#the-income-above-a-threshold)).

**The arithmetically wrong variant scored four times better and was not taken.** When
the schedule was added, applying `T(t)` directly to SOI-year incomes, a 2031 threshold
against a 2023 income, would have put CBO Option 45's top-four-brackets row at 3.61%.
The correct conversion put it at 17.86%, worse than the 14.31% a fixed threshold gave.
Later changes to the response, to the timing and to the income in each bracket have moved the row
to 4.4%.

**Which rows get a schedule is fixed by rule, not by proximity.**
`STATUTORY_BRACKET_SCHEDULE_RULE` (`fiscal_model/validation/core.py`): a record's
threshold is read from the schedule **if and only if** its own source describes
the boundary as a statutory ordinary-income bracket; the record declares the
bracket *index* (1–7) and the schedule supplies the four dollar amounts per year.
An amount a source states in its own words stays where the source put it, however
close it sits to a bracket floor — **numeric coincidence is not evidence**, and
the trap is real: `$20,000` **is** `tp_bracket_2_hoh` in CY2033, and CBO's Option
46 still means $20,000. A test asserts the coincidence, the record's `None` and
the rule's own sentence together.

Schedule vintage is matched to the scored baseline vintage, the same discipline
`build_scorer_for_vintage()` already imposes — `exact` for January 2025 and
February 2026, **`nearest_vintage`** for the February 2024 Options battery, since
`cbo-data`'s oldest `tax_parameters` edition is June 2024. That substitution is
graded in the data. Its size was measured when the schedule was added: scoring that
row with the actual 2025 floors of Rev. Proc. 2024-40 gave −$671.20B against −$671.21B,
a difference of $0.01B.

### What the Alternative Minimum Tax Takes Back

A return pays the higher of two taxes: the regular one and the alternative minimum tax (AMT),
which has two rates of its own. When the ordinary rates go down, the regular tax of some returns
falls under their AMT, and they keep only part of the cut. When the rates go up, a return on the
AMT pays nothing more until its regular tax has caught up. A surtax is added to both taxes, so the
AMT takes nothing back from it.

`fiscal_model/amt_on_rate_changes.py` works this out on the returns that price the deduction for
state and local taxes ([SALT Cap](#salt-cap)): the IRS tables of 2023, taken to each year with
CBO's incomes and number of returns. Each return gets the change on its own ordinary income above
the threshold, and the higher of the two taxes is taken again. The share of the change that is left
multiplies the static effect of the year.

The 2025 tax law leaves almost nobody on the AMT, so on today's law it takes nothing from a rate
increase. A large cut brings it back. Of the five-point cut of every rate it takes $1,055.3B over
ten tax years, out of $7,656.9B, and $27.0B of the two-point cut above $50,000, out of $1,791.5B.

CBO's older options were priced on the law before that, in which the AMT came back in 2026. There
it takes 13.2% of one more point on every rate in 2026. The Joint Committee's worked example of the
same change has 11% for tax year 2015: $7.3B of $65.6B
([JCX-75-15](https://jct.gov/getattachment/0308b4da-ff48-4e9e-92f6-3592eb6a45ac/x-75-15-4776.pdf),
p. 41).

**What is left out.** The returns stand for groups of taxpayers, and special deductions that put
single people on the AMT are not in the tables. On the older law they give $50B to $54B of AMT in
2026, where CBO has $76B to $83B, and on today's law none, where CBO has $7B. So the calculator
takes back too little rather than too much.

### Data Source: IRS SOI

We use IRS Statistics of Income (SOI) Table 1.1, Table 1.2 and Table 3.3 to obtain:
- Number of returns by income bracket
- Total taxable income by bracket
- Tax liability by bracket
- The **filing-status composition** of each AGI class (Table 1.2, tax year 2023)

```python
from fiscal_model.data import IRSSOIData

irs = IRSSOIData()
bracket_info = irs.get_filers_by_bracket(year=2023, threshold=400_000)
# Returns: {'num_filers': 3.82M, 'avg_taxable_income': 1.01M, ...}
```

**Tax-year basis and data lag.** SOI tables are compiled on a **tax year**
(calendar-year) basis, while every score in this document is reported over a
**fiscal-year** budget window. The repository ships Table 1.1 and Table 3.3 for
tax years **2021, 2022 and 2023** (`fiscal_model/data_files/irs_soi/`), and
a surtax takes the **latest available year** unless it sets
`data_year` — so production scoring runs on **tax year 2023**
(`policies_core._estimate_from_irs_data`; confirmed by the `irs_soi` row of
`python scripts/run_validation_dashboard.py`, which reports `latest 2023`).
The returns behind a change of the ordinary rates are of 2023 too.
SOI runs roughly two years behind the current tax year.

### Credits and Deductions

Credits, deductions and exclusions do not use the generic base. Each has a method of its
own: see [Tax Credits](#tax-credits), [Tax Expenditures](#tax-expenditures) and
[Premium Tax Credits](#premium-tax-credits-aca).

---

## Behavioral Response

### Elasticity of Taxable Income (ETI)

Taxpayers respond to rate changes by adjusting reported taxable income through a combination of labor supply, avoidance, and evasion channels:

```
%ΔTaxable_Income = -ETI × %Δ(1 - marginal_rate)
```

The **behavioral offset** shrinks the magnitude of the static estimate:

```python
behavioral_offset = static_effect * ETI * w   # signed, same sign as static
```

`w` converts the elasticity into a share of what the change raises before anyone responds. For a change
of the income tax rates it comes from the formula of Saez, Slemrod and Giertz (2012, *JEL* 50(1), eq. 3),
worked out for two groups of people and added up (`fiscal_model/behavioral_weight.py`):

```
ETI × w = Σ over the two groups of  e × τ/(1−τ) × Z  ÷  income above the floor of everybody
```

- **People whose next dollar is in the top ordinary bracket** respond with the policy's elasticity, 0.25
  unless a reader types another.
- **Everybody else** responds with 0.03, the middle of the 0.00 to 0.06 that the Joint Committee on
  Taxation measured where the old 15% bracket ended
  ([JCX-2-17](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf),
  part IV). For people in the 24% to 35% brackets that is an assumption, because the measurement is from
  the middle of the income range. A typed elasticity moves this one in proportion.

`τ` is CBO's statutory ordinary rate (publication 53724, via `cbo_tax_parameters`) on the last dollar of
a return, in its own filing status's schedule and under the law of the year, averaged over the group's
income. `Z` is all the ordinary income of the group's people above the floor. Both are read for each year
from the returns behind [the income above a threshold](#the-income-above-a-threshold). A surtax reads them
from the IRS's classes of 2023. The rates are federal only; state and payroll rates are not in them.

| One more point on income above (2023 dollars) | The response takes, tax years 2026 to 2035 |
|---|--:|
| $0 | 3.7% |
| $50,000 | 6.2% |
| $200,000 | 12.6% |
| $400,000 | 18.6% |
| $1,000,000 | 23.0% |

Until December 2026 everybody responded like people at the top, and one more point on every rate lost 8.6%.
Tax Foundation gives 0.25 to income in the top bracket and none to the rest
([methodology, July 2026](https://taxfoundation.org/wp-content/uploads/2026/07/ModelMeth26.pdf), p. 4), and
the Tax Policy Center's elasticity rises with income to 0.25 for the top 0.1%
([description](https://taxpolicycenter.org/projects/resources/tax-model-resources/brief-description-tax-model)).
The formula itself replaced a flat `w = 0.5` in an earlier lane
([SSG](../planning/lanes/SSG_bracket_behavioural_offset.md)).

**The top is the least certain part.** CBO has priced more points on the two highest brackets in three
volumes. Its figure is 79% of what the calculator has before anyone responds in the volume of 2018, 78%
in that of 2020 and 65% in that of December 2026. The calculator keeps 81%, 79% and 82%, so on the
newest one it is 27% over CBO ($449.2B against $353.3B). CBO prints no size for the response, and its
page on the option ([62984](https://www.cbo.gov/budget-options/62984)) does not say what changed.

A change in ordinary rates uses this formula for all of its income. A surtax uses it, with the same two groups and in the form for larger changes, for the income that is not gains or dividends ([Surtaxes on All Income](#surtaxes-on-all-income)). Capital gains, corporate, payroll, estate, credit, tax-expenditure and tariff policies each have a response rule of their own, described in their sections below, and never read `w`. A `TaxPolicy` that is not an income tax rate change keeps the flat 0.5, which has no source. None of the proposals on the website takes a response from it.

*(This line carried a leading minus until the 2026-09 docs sync. `TaxPolicy.estimate_behavioral_offset` returns `static_effect * self.taxable_income_elasticity * self.behavioral_erosion_weight()`, a signed value with the static effect's own sign, so the minus was a transcription error. Reading it as written is the defect PR #119's sweep found in seven modules.)*

#### The sign contract every module must follow

`fiscal_model/scoring_engine.py` books a score as
`static_deficit = static_spending − static_revenue`, then
`deficit_after_behavioral = static_deficit + behavioral`. The quantity handed to
`estimate_behavioral_offset` is the **static revenue** effect for that year, not
the deficit effect. So:

- an offset carrying the **same sign as the static revenue effect erodes** it —
  a tax increase raises less than its static figure because the base shrinks, a tax
  cut loses less because the base grows. `TaxPolicy` implements exactly this, and
  the final effect is `static × (1 − ETI × w)`, which shrinks the magnitude
  whichever way the static points;
- an offset carrying the **opposite sign magnifies** it, which is backwards in both
  directions at once;
- an offset whose magnitude exceeds `|static|` is not erosion either, even when
  correctly signed — it flips the score's sign.

A 2026-09 sweep (PR #119) probed all fifteen implementations at the function
(`f(+100)` and `f(−100)`, the sign rule the class implements regardless of what its
own factories produce) and at the score (an increase and a cut of equal size through
the engine). **Seven were against the contract**: `AMTPolicy`, `EstateTaxPolicy` and
`PremiumTaxCreditPolicy` were **inverted** — all three carrying the identical
comment pair `# Reduces revenue gain` / `# Reduces revenue loss` above a
`return -total_offset`, one copy-paste in three files by an author who read
`behavioral` as a quantity the engine *subtracts* — and `CorporateTaxPolicy` in
`reported` mode, the `TaxCreditPolicy` fallback branch, `IRSEnforcementPolicy` and
`InternationalTaxPolicy` returned **`abs()`**, eroding whichever direction happened
to match and magnifying the other. The magnification was not small: AMT booked 25%
more than its own static in both directions, corporate `reported` 12.5% more on a
rate **cut**, international 15%, PTC 13% on a repeal. Six were fixed with
`math.copysign` (and, in `credits_core.py`, by dropping an `abs`); no elasticity
value, base or growth rate changed.

**The contract's one exception is `TaxExpenditurePolicy`, and since PR #128 it
is settled per reform rather than per module.** An offset may legitimately carry
the *opposite* sign when a source says the behavioral response raises revenue —
a second channel, not a haircut on the first. **"One direction" was the defect,
not "which direction":** CBO's Option 49 puts four alternatives over the same
deductions in one table and its own 2022 discussion (`budget-options/58635`)
gives them **three different behavioral directions**, and CBO's charitable
option reverses its verdict for a *floor* design, because a taxpayer can bunch
gifts to clear a floor and a rate ceiling offers no such move. So
`TaxExpenditurePolicy` carries an `OffsetDirection` keyed on the **reform**
— `(expenditure type, action)`, each entry holding the source sentence that
establishes it — with `erode` the default and `magnify` only where a source says
the response **raises** revenue. The question is well posed here because JCT
states (JCX-48-24, report p. 12) that tax-expenditure calculations *do not*
incorporate behavioral change, so the offset is the whole behavioral
adjustment; and the itemization margin is already inside the base, because JCT
counts a deduction only to the extent total itemized deductions exceed the
standard deduction (p. 4).

| Reform | Source | Direction |
|---|---|---|
| Cap employer health (and CBO Option 56) | CBO 60557 Option 56, report pp. 66–67: "revenues would also increase because fewer workers would enroll in employment-based coverage" | **magnify** |
| Cap charitable (28% benefit-rate ceiling) | CBO 58635 alt 3, the identical design: "an effect that would increase tax revenues" | **magnify** |
| Eliminate SALT deduction | CBO 58635 alt 2, this exact reform: "would further decrease their itemized deductions and increase their tax liability" | **magnify** |
| Repeal the SALT cap | the mirror of alt 2, priced by Yale Budget Lab — new itemizers then deduct mortgage interest, $323B → $497B | **magnify** |
| Eliminate the mortgage deduction | Poterba & Sinai, NBER WP 14253 §6.1 / Table 8: $72.4B with no behavioral response, $61.9B with portfolio adjustment, "about 85 percent" | **erode** — *flipped* |
| Eliminate step-up at death | CBO `budget-options/54792`: "heirs might choose to delay the sales … and thereby reduce their tax liability" | **erode** |
| Cap retirement contributions | CBO `2018/54799`: the Roth-conversion constraint "would reduce revenues by $6 billion" inside the window | **erode** |
| Eliminate like-kind exchanges | no source found | **erode** (default) |

**Of these eight reforms, four magnify on a document and four erode, one of them by
default because no source was found. Exactly one scored row's direction flipped**:
`eliminate_mortgage`, −$330.4B → **−$270.3B**, 10.1% →
**9.9%**. It stays Acceptable, so no constant was retuned and no preset moved.
The price was pre-registered and paid in the leave-one-out suite —
`Expenditures` **35.7% → 37.5%**, the suite **29.6% → 30.1%** — because the old
−5.1% was two errors canceling: the held-out annual is JCT's $25.0B against
the fitted $26.2B, a static path 4.5% low, and magnifying it by 10% put the
score 5.1% high. `CONVENTION_EXCEPTIONS` is now a set of **policies** rather
than class names — the whole of `TaxExpenditurePolicy` had been exempt, so the
contract said nothing about any reform that class could express — and
`test_no_whole_class_is_exempt_from_the_contract` fails if any class ever has
all its cases exempted again. At that merge the audit read **14 correct, 1 convention, 1
zero**, against 13/1/1 at the branch point and 6 correct against 7 defects at
PR #119's. It now covers 24 cases and reads 16 correct, 1 convention and 7 zero
(`python scripts/audit_offset_signs.py`). The seven zeros add no response of their own: money
for the IRS, the employer health limit, the monthly child credit, the limit on what people
owe, the SALT cap, the write-off of equipment and the 2017-law extension. A bill that cuts one tax and raises another, such as
the Keep Your Pay Act, is judged by the part that people respond to.

**The magnitudes were unsourced on all five entries when this was written, and
Wave D's PR #157 sourced two of them.** The paragraph is corrected here rather
than deleted, because its own arithmetic turned out to be wrong. Mortgage repeal
moved **0.10 → 0.14502762**, which is `1 − 61.9/72.4` from Poterba & Sinai,
*Income Tax Provisions Affecting Owner-Occupied Housing* (NBER WP 14253, §6.1 and
Table 8) — the paper's own "about 85 percent", not the 15% quoted above. The
charitable benefit-rate ceiling moved **0.40 → 0.22077987**, and the route
matters: CRS R40518 supplies only a central **price elasticity of ε = 0.5**
(report p. 27; band 0.1 / 0.5 / 0.79), which is converted through the module's own
identity

```
e = c · Σ A_b · ε · (m_b − c)⁺ / (1 − m_b)  ÷  Σ A_b · (m_b − c)⁺
```

evaluated at `c = 0.28` on the existing SOI Table 2.1 charitable distribution,
**because a price elasticity and a share of a revenue effect are different
quantities**. The "something nearer 18%" above is **not reproducible**: at a 37%
marginal rate the factor is `c/(1 − m) = 0.28/0.63 = 0.4444` per unit of ε, so 18%
would require ε = 0.405, which CRS does not print. Read the 18% as an estimate
made in passing. Two findings came out of the conversion. The shipped 0.40
**inverts to ε = 0.906 — above CRS's own published high of 0.79 by 15% and above
its central 0.5 by 81%**. And **a magnitude is a property of the reform for a
second reason directions are**: tightening the ceiling 28% → 15% roughly halves
the share, **0.2208 → 0.1140**, because the recapture rate *is* the cap rate — so
a module-wide constant would have over-magnified CBO 60557 Option 49's 15%
alternative by 94%, and the shipped 0.40 by 251%. **Three magnitudes remain
unsourced with their searches recorded** — employer health 0.20, retirement 0.30,
SALT 0.05 — and `BEHAVIORAL_ELASTICITIES` keeps all five values as the documented
fallback. SALT's became zero on 2026-12-26. CBO and Yale support a direction and no source
gives a size. Part of what Yale priced is now worked out as well: people who start to itemize
can deduct their mortgage interest too. Employer health was the one
that mattered when this was written, since it is the only one of
the three sitting on an out-of-sample row (CBO Option 56, **12.8%**); the one
published elasticity near it prices employer *offer* rates by firm size (−0.07 at
1,000+ employees through −1.14 at the smallest), which is the channel Option 56's
own text ranks **below** plan switching, so the finding is that the available
elasticity is attached to the wrong half of the mechanism rather than that none
exists. **A sixth sign
defect turned up in the same pass, in a place neither end of the pipeline
looks.** `estimate_expenditure_revenue()`, a public helper the package exports,
aggregates in **revenue** space and returned `static + behavioral`, where the
offset it adds is the engine's **deficit**-space quantity — so it disagreed with
the engine before this lane and would have disagreed in the opposite direction
after it. The test covering it asserted `net_effect == static + offset`, a
tautology that passes under either sign. **A sign contract enforced at the two
ends of a pipeline says nothing about the middle of it.**

`tests/test_offset_sign_contract.py` enforces all of this. It probes ±$100B in both
directions, and it includes
`test_every_offset_implementation_is_covered`,
which greps the package for `def estimate_behavioral_offset` and fails if a class
is missing from the case list — because "a module nobody swept" is how all four
previously-found defects got in. Note that `CapitalGainsPolicy` has no
function-level sign rule to probe: it ignores `static_effect` and rebuilds the
response bracket by bracket, so it is classified from the window instead, where it
erodes in both directions. And the `IRSEnforcementPolicy` of that time returned a static of exactly
0.0 for a funding cut, so its `abs()` was unreachable through its own constructor —
which is why the sign must be probed at the function and not only at the score. A
clamp is not a contract.

### ETI Values in the Literature

| Source | Estimate | What it covers |
|--------|----------|----------------|
| [Saez, Slemrod and Giertz (2012)](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf) | 0.12 to 0.40 | The standard review's range for the best long-run estimates; it uses 0.25, about the middle, in its examples |
| [Gruber and Saez (2002)](https://www.nber.org/papers/w7512) | 0.40 | All taxpayers; 0.57 for incomes above $100,000 |
| [Joint Committee on Taxation (January 2017)](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf) | 0.1 to 0.4 | Its reading of most studies that compare groups before and after a tax change |

The Joint Committee's staff use elasticities that rise with income and do not publish
the values. The same document reports its own measurement where the old 15% bracket ended, 0.00 to
0.06, and warns against using zero for high incomes. No published figure was found for the elasticity CBO or the Treasury uses.
Until December 2026 this table credited 0.25 to CBO and to the Joint Committee without
a document.

**Default**: 0.25 for people in the top ordinary bracket and 0.03 for everybody else. A policy's
`taxable_income_elasticity` is the first, and the second moves in proportion.

### Capital Gains: Realizations Elasticity

**The response is to the tax rate, not to the net-of-tax rate.** The realization
literature reports an elasticity defined as the percentage change in
realizations over the percentage change in the *capital gains tax rate*, and the
functional form behind it is semi-log. CRS R48562, *Boundaries on the Long-Run
Realization Response to Changes in Capital Gains Taxes* (2025), states both
(pp. 1 and 13): `R = B·exp(−b·t)`, so `ε(t) = b·t`. The module therefore applies

```
R₁ = R₀ × exp(−b × (τ₁ − τ₀))        b = elasticity / reference rate
```

Until Wave 2 it applied `R₁ = R₀ × ((1−τ₁)/(1−τ₀))^ε` — an elasticity with
respect to the **net-of-tax** rate — using values the literature reports on the
**tax** rate. That understates the response by roughly `(1−τ)/τ`: at τ = 23.8% a
nominal ε = 0.8 is an effective tax-rate elasticity of **0.25**, a third of
anything in CRS's Table 4. The unit error, not a parameter choice, was most of
why every rate-change row over-predicted.

Two properties come free with the correct form and neither is a second
parameter. The implied elasticity `ε(τ) = b·τ` **rises with the rate**, so the
top bracket responds more than the 15% bracket to the same percentage-point
change. And there is a **revenue-maximizing rate**, `τ* = 1/b`.

**Frozen elasticity parameters.** One set for every scored case — the
`CapitalGainsPolicy` dataclass defaults, per owner Decision 3 of
[`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md). The
`scenarios.py` per-case behavioral tuples earlier revisions of this file
described no longer exist.

| Parameter | Value | Source |
|-----------|------:|--------|
| `persistent_elasticity` | 0.72 | Dowd, McClelland & Muthitacharoen (2015), *New Evidence on the Tax Elasticity of Capital Gains*, NTJ 68(3) |
| `transitory_elasticity` | 1.20 | same |
| `elasticity_reference_rate` | 0.22 | CRS R48562 Table 4 note — the tax rate its estimates are adjusted to |

That gives **b = 3.273** and **τ\* = 30.6%**. JCT's own working coefficient is
**3.1** (CRS R48562 p. 8, supplied by the committee) and Treasury's is 0.72 at
22%, the same as DMM's — agreement to within 6%, which is the cross-check that
this is a unit fix rather than a tuning knob. Agersnap & Zidar (2021) estimate a
much lower 0.3–0.5 and imply a higher τ\*; they are named in the docstring as
the alternative and are deliberately **not** used.

The transitory coefficient is a **retiming** response, so it applies in the
enactment year only, and only to the share of the base a taxpayer can choose
when to realize: net long-term gain (IRS SOI Table 1.4A), **87.7%** of the base
at threshold 0. Qualified dividends and capital-gain distributions have no
timing margin and do not get it.

**The base is IRS SOI Table 3.5.** Table 3.5 publishes, for every AGI class, the
income actually taxed at each preferential rate and the tax it generated, so a
rate change applies to each bracket's own price rather than to one blended
aggregate. At threshold 0, tax year 2023 (the §1411 NIIT surtax is added where
the AGI class lies above its threshold):

| Bracket | Realizations | Effective rate |
|---|--:|--:|
| 0% | $66.8B | 0.0% |
| 0% + NIIT | $13.9B | 3.8% |
| 15% | $81.1B | 15.0% |
| 15% + NIIT | $263.1B | 18.8% |
| 20% + NIIT | $682.6B | 23.8% |
| **Total** | **$1,107.7B** | |

**And it is projected across the window.** SOI reports a tax year; a ten-year
score prices ten later ones. Realizations are a flow off the accrued-gains stock
at the observed hazard — `R = h·A` — so the flow grows at the rate the stock
already grows at, **5.80%/yr**, the Federal Reserve Distributional Financial
Accounts' 1998–2024 net-worth CAGR (`realizations_projection_factor`). Holding it
flat instead would assert a hazard falling 5.8% a year, which is a behavioral
claim nobody made, and no new constant enters either way. The projection applies
only where the base's tax year is known: a caller who supplies
`baseline_realizations_billions` supplies an aggregate whose vintage this class
has no field for, so that base is used exactly as given.

**Sales made a year early.** Before a higher rate people sell sooner, and the
first-year part of the response takes those sales out of the year the change starts.
They are made in the year before and pay today's rate there. With a lower rate people
wait, and the year before loses that tax. It is worked out from the same elasticities
as the first-year part, and it arrives like any other tax on gains, 45% in its own
fiscal year and 55% in the next
([lane record](../planning/lanes/REVIEW_income_tax_timing.md), section 7). For a change
that starts in January of the first scored year, only the 55% falls in the ten years.

**What CBO's figures imply.** CBO has priced two more points on every gain in four volumes, and
the Joint Committee made those estimates. On the calculator's base, timing and first-year response,
the lasting elasticity that would reach each figure is 0.71 (2018), 0.72 (2020), 0.65 (2022) and 0.69
(2024). The calculator's 0.72 was fixed in September 2026, before the timing and the early sales were
in the method, and is not set from them. `tests/test_receipts_timing.py` works the four out again.

**What the rate channel does not do.** 5.80% is a net-worth CAGR carried forward,
not a realizations projection: CBO's
own baseline returns realizations toward a historical share of GDP, and tax year
2023 is a trough ($1,283.6B in 2022, $943.4B in 2023, $1,368.1B in 2024). The
level anchor is probably low and the growth possibly high, in opposite
directions, and neither is corrected.

### Surtaxes on All Income

A surtax on total income reaches wages, business income, gains and dividends alike, and
people answer differently for each. `fiscal_model/surtax.py` splits the income above the
threshold into two parts. Until December 27, 2026 the whole of it had the weaker response
of ordinary income
([lane record](../planning/lanes/REVIEW_congress_surtax.md)).

- **Gains and dividends** respond as in the section above, with the same lasting and
  first-year elasticities, the same growth of gains, and the same effect of unsold gains on
  later sales. The IRS tables on gains have no filing status, so each income class's gains
  are shared by the AGI of each status in it. All the gains of the people above the
  threshold count, because each of their sales is taxed at the higher rate. On the
  Millionaires Surtax Act this part takes $885.0B of the $2,062.0B that the tax would
  raise on the incomes of 2027 to 2035 before anybody responds.
- **Other income** responds with the elasticity of 0.25 where people are in the top bracket
  for ordinary income, and of 0.03 below it. Each dollar that is no longer reported loses
  today's rate `τ` plus the surtax `s`. For a small change this is the formula of
  [ETI](#elasticity-of-taxable-income-eti). It takes another $427.2B:

```
lost per dollar of income = (τ + s) × (1 − ((1 − τ − s) / (1 − τ))^0.25)
```

- **Steps.** Where a surtax has several thresholds, people above the highest one respond to
  the whole added rate, and not to each step by itself.
- **The first year.** `first_tax_year` is the first year of the tax where that comes after
  the first year of the ten that are scored. Sales that people make early to beat the tax
  are missing in that year and pay today's rate in the year before. On the Millionaires
  Surtax Act, which starts in 2027, that brings $52.6B at today's rates in fiscal 2026 and
  2027.
- **When the money arrives.** The tax on gains and on other income arrives
  [as for other changes](#when-the-money-arrives), so the last year's tax falls partly
  outside the ten years.

**How far from the published figures.** The five option checks on surtaxes are 12.9% off on
average. All five are under their figures, by 0.1% to 47.9%. The largest gap is the surcharge the House passed in 2021, of 5% above $10 million and 8%
above $25 million, where the two responses take 74% of what the calculator says the tax would
raise before them. The Joint Committee does not print its own response. The Budget Lab at Yale
has $1.5 trillion for a surtax of 10 points above $1 million, and the calculator has $788.3B
for the same design. With the response of gains in the Budget Lab's
[public code](https://github.com/Budget-Lab-Yale/Tax-Simulator/blob/main/src/behavior/kg/62.R)
in place of its own, and none of other income, the calculator gives $1,404B.

**What is left out.** Estates and trusts, which these surtaxes also reach. The deduction for
interest on money borrowed to invest.

### A Limit on the Tax People Owe

The Working Americans' Tax Cut Act (S. 4083) keeps today's rates and deductions and adds a
limit. The income tax before credits may not exceed 25.5% of the income above $46,000, for
people whose income is below 1.75 times that amount. The amount is $92,000 on a joint return
and $64,400 for a head of household, and it rises with the consumer price index (CPI-U). The
bill pays for this with a surtax on high incomes, which has a page of its own and is
[scored as above](#surtaxes-on-all-income). `fiscal_model/tax_exemption.py` works out what
the limit costs ([lane record](../planning/lanes/REVIEW_congress_exemption.md)).

- **The returns** are those that price the [SALT cap](#salt-cap): the IRS's of 2023 in 15
  income classes and four filing statuses, with who itemizes, carried to each year with
  CBO's projections. Each group of returns owes today's tax or the limit, whichever is
  smaller.
- **Today's tax** has CBO's brackets and standard deduction for the year, and the five
  deductions that the 2025 law put beside it (`fiscal_model/additional_deductions.py`). The
  one for people of 65 and over follows the law's own amounts. Those for tips, overtime and
  car loans end after 2028 and are what people claimed for 2025, by income band, in
  Treasury's data. The one for gifts of people who do not itemize is a share of income, set
  so that it costs what the Joint Committee on Taxation expects for fiscal 2027, $7.8B
  ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)).
- **Income** under the limit counts the Social Security benefits that are not taxed. The IRS
  tables say which returns belong to someone of 65 or over, and the Census Bureau's survey
  says what they receive. The number of returns with benefits is set so that the taxed part
  comes to CBO's projection of it.
- **The child credit** comes after the limit. A family that owes less than its credit is paid
  only a part of the rest, so a lower tax also takes some of the credit away. How many
  children there are, by filing status and income class, comes from the survey.
- **Other credits** take the same share of the tax that is left as they do today. A part of
  them is paid out when the tax falls. The IRS's Table 3.3 gives that part for each income
  class.
- **No response is added.** The Joint Committee measured an elasticity of taxable income of
  0.00 to 0.06 where the old 15% bracket ended
  ([JCX-2-17](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf),
  part IV).

**Checks.** Today's tax before credits comes within 0.7% of CBO's projection in every year.
The child credit of 2026 comes to $125.4B, of which $33.6B is paid as a refund. The Joint
Committee has $127.6B and $46.6B for fiscal 2026
([JCX-56-26](https://www.jct.gov/getattachment/ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf)).
With 50% more children on the returns of single parents, the limit costs $0.6B a year less.

**The score.** The limit costs $1,418.0B over FY2026–2035. In 2026 it lowers the tax of 65.4
million returns. Over calendar years 2026 to 2035 it costs $1,469.4B, and that is the figure
to set beside Tax Foundation's, which has whole calendar years. Tax Foundation has
[$1,563.0B](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/)
and Penn Wharton
[$1,366.5B](https://budgetmodel.wharton.upenn.edu/p/2026-03-16-working-americans-tax-cut-act-revenue-and-distributional-effects/).
The first score was $1,505.7B, written down before either figure was opened. It left out the
credits that are paid out and four of the five deductions. The correction was planned in
writing before it was made. It and the [new household file](#the-household-file) take the score
further from Tax Foundation's, from 3.7% under it to 6.0%.

**The bill's surtax** raises $781.3B here, $1,476.7B by Tax Foundation's estimate and
$1,630.4B by Penn Wharton's. Most of that gap is the response of gains and dividends, as in
the section above. So the whole bill adds $636.7B to the deficit by these scores and $86.4B
by Tax Foundation's, and it lowers the deficit by $263.9B by Penn Wharton's.

**What is left out.** Returns with less than $15,000 of income in 2023, which owe almost
nothing. Income earned abroad that is not taxed, which the bill counts. A family's whole
income stands in for its earnings in the refund of the child credit.

### A Larger Standard Deduction

The Keep Your Pay Act (S. 4042) would raise the standard deduction to $37,500 for one person,
$56,250 for a head of household and $75,000 for a couple. In 2026 it is $16,100, $24,150 and
$32,200. The bill also has the monthly child credit of the
[American Family Act](#the-american-family-acts-monthly-credit-against-todays), a larger
earned income credit for workers without children, and rates of 41% and 43% in place of 35%
and 37%. `fiscal_model/keep_your_pay.py` adds up the four parts, and
`fiscal_model/standard_deduction.py` prices the deduction and the rates
([lane record](../planning/lanes/REVIEW_congress_keep_your_pay.md)).

- **The returns** and today's tax are those of the section above, with the same deductions
  beside the standard one. Each group of returns takes the standard deduction or itemizes,
  whichever leaves the lower tax, under today's law and under the bill. Of the returns with
  at least $15,000 of income in 2023, 24.1 million itemize in 2026 under today's law and 4.4
  million under the bill.
- **The alternative minimum tax** allows no standard deduction, so it takes part of a larger
  one back from the people who owe it.
- **The order.** Today's child credit ends first. The deduction is priced on the tax before
  that credit, and the higher rates on the income that is left after the deduction. Penn
  Wharton starts with the deduction. In its order $126.1B moves from the deduction to the child
  credit, and the total stays the same.
- **Other credits** take the same share of the tax that is left as they do today, and part of
  them is paid out, as in the section above. If nobody lost any of them, the deduction would
  cost 3.9% more, and the limit in the section above 10.2% more.
- **The two credits** are worked out for each family in the Census Bureau's survey, like
  [the credit of 2021](#the-2021-credit-for-workers-without-children-against-todays). The
  monthly child credit has the bill's later base years, so $300 is the amount for 2026. A
  worker without children would get 15.3% of up to $9,820 of earnings, at most $1,502 in 2026
  against $664 today, from age 19 and with no upper age limit.
- **The higher rates** start from CBO's income in the two brackets, as
  [on the pages about tax rates](#the-income-above-a-threshold). They raise 6% to 7% less here than
  they would alone, mostly because the larger deduction leaves less income in the two brackets.
- **The response.** People respond to the higher rates as on those pages, which in 2026
  takes back 17.7% of what they raise. No response to the larger deduction is added. The Joint
  Committee measured an elasticity of taxable income of 0.00 to 0.06 at incomes it reaches.
- **When the money arrives.** Of a year's deduction 70% counts in the same fiscal year, of the
  monthly child credit nine months, and of the credit for workers without children a tenth
  ([shares](#when-the-money-arrives)).

**Checks.** Today's tax before credits is between 0.8% under and 0.2% over CBO's projection
in every year. The same code gives $1,158.6B for the larger deduction in the 2025 law, over tax
years 2025 to 2034, where the Joint Committee has $1,424.7B
([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)). That is 18.7% under, and the plan
had allowed 15%. Two things explain it. The committee's amounts fit an order in which the
relief from the alternative minimum tax comes before the deduction, which would give
$1,330.1B. If nobody lost any other credit either, the result would be $1,434.1B.

**The score.** The bill costs $5,746.2B over FY2026–2035: $5,502.7B for the deduction, $1,373.9B
for the child credit and $67.9B for workers without children, less $1,198.3B from the higher
rates. [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/)
has $6,712.5B, the [Budget Lab at Yale](https://budgetlab.yale.edu/research/senator-bookers-keep-your-pay-act)
about $5.4 trillion and [Penn Wharton](https://budgetmodel.wharton.upenn.edu/p/2026-03-11-the-keep-your-pay-act-budgetary-and-distributional-effects/)
$4,985.0B. The calculator's first score, $6,118.3B, was written down before any of the three was
opened. It moved with the change in [when the money arrives](#when-the-money-arrives) and in how
much people below the top bracket respond, with the [household file](#the-household-file) twice,
and with [the income above a threshold](#the-income-above-a-threshold).

Tax Foundation's estimate has whole calendar years. Over calendar years 2026 to 2035 it costs
$5,906.9B here. That is 12.0% under Tax Foundation's, mostly because of the child credit, where Tax
Foundation is 31% over the calculator and 42% over Penn Wharton. The deduction is 2.9% under Tax
Foundation's, and the higher rates raise 16.2% more. More than half of the distance to Penn Wharton
is timing. It counts most of a year's tax cut in the next fiscal year, when refunds are paid. On its
timing the calculator's three tax cuts come to $6,437.4B, and Penn Wharton has $6,430.8B.

**The table of who pays** adds up the families of the [household file](#the-household-file), before
people respond. The survey does not say who itemizes, so what the deduction gives and the rates
take is scaled to the amount from the returns, in each of the 15 income classes.

**What is left out.** Returns with less than $15,000 of income in 2023, and estates and trusts,
which also pay the two highest rates. The bill's payments to Puerto Rico and the other
territories, and its choice of an earlier year's income for the two credits.

### Step-Up Basis at Death

Under current law unrealized gains are forgiven at death, so holding until death
avoids the tax entirely.

#### The proposal on the site

The site's proposal taxes the gain on what a person leaves as if it had been sold, with
no exemption and at today's rates (`create_gains_at_death_tax`). It is the second
alternative of [CBO's Option 47](https://www.cbo.gov/budget-options/62994), December
2026. The score uses the flow of gains and the reliefs described below. Nothing is added
for people who would sell sooner once waiting no longer avoided the tax.

It scores **−$320.1B** over FY2026–2035. The tax on a death is settled with the return that is due
the next April, so nothing arrives in fiscal 2026. With an exemption of $1 million a person it would
score −$113.6B. Over CBO's ten years the calculator has −$340.6B and CBO −$757.5B, so it
reads **55.0% under**. Most of that gap is the amount of gain there is to tax. For fiscal
2026 the Joint Committee on Taxation, which estimated CBO's option, puts the income tax
lost on gains at death at $77.6B
([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), Table 1). The Treasury
puts it at $40.3B
([*Tax Expenditures*, FY2027](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2027.xlsx),
line 75), and the calculator has $38.4B for deaths in 2026.

Until December 2026 the page repeated $43.6B a year, an amount typed in to come near a
−$500B figure that no document prints, for a design that exempted the first $1 million. The
older factory, `create_eliminate_step_up_basis`, still carries that amount. No page uses it.

#### Lock-in, when a rate changes too

**Lock-in is not a multiplier.** The `5.3×` and `2.0×`
`step_up_lock_in_multiplier` earlier revisions of this file described were
deleted in Wave 2, along with `no_step_up_avoidance_multiplier`. The wedge is
derived instead. A share `ω = m/(h+m)` of the accrued-gains stock leaves it at
death rather than by sale, where `h` is the observed realization hazard and `m`
the mortality-weighted death-exit rate, so those gains are never taxed while
step-up survives. The price of realizing now is `τ·(1 − (1−ω)·d)` with step-up
against `τ·(1 − d)` once death is a realization event, where `d` discounts the
deferral over the expected holding horizon `1/(h+m)`:

| Quantity | Value | Where from |
|---|--:|---|
| Realization hazard `h` | 2.35%/yr | SOI realizations over the DFA accrued-gains stock |
| Death exit rate `m` | 2.65%/yr | NCHS *United States Life Tables, 2022* (NVSR 74-02) Table 1 against DFA net worth by age of head |
| Escape share `ω` | 53% | `m/(h+m)` |
| Holding horizon | 20 years | `1/(h+m)` |
| `deferral_discount_rate` | 4% | module default |
| **Lock-in wedge** | **1.44×** | `CapitalGainsPolicy.lock_in_wedge()` |

DMM estimated their elasticity under current law, so the literature `b` is the
**with**-step-up value; eliminating step-up divides it by the wedge, and that
division is the whole difference between the with- and without-step-up scores.
Realizations that do not happen stay in the stock, which then supplies later
realizations and a larger flow of gains at death; that feedback is tracked as a
**ratio** to the baseline stock (`stock_ratio`), so the baseline's own growth
cancels and no growth rate enters the realizations flow.

#### The flow of gains transferred at death

The flat **$54B/yr** constant this section used to quote is gone as well.
Poterba & Weisbenner (2001) Table 8 report, from the 1998 Survey of Consumer
Finances, expected estates of $118.9B/yr and expected unrealized capital gains at
death of $42.8B — **36% of estate value** — on the convention that transfers to a
surviving spouse are not realization events. Both are carried as shares of
household net worth in the same year and grown with the Financial Accounts stock,
so the flow is indexed to the asset stock rather than frozen at a constant:
**$196.2B in 2025**, spread over **3,384,194 decedents**.

The count is **not** taken from that same flow, and since Wave C it no longer
can be. `estate_flow_rate` is a **dollar** ratio — expected estates over
household net worth — and using it as a *headcount* rate gave 408,532 decedents
a year against roughly 3.09 million NCHS deaths, while the same module has
priced the lock-in wedge and the accrued-gains stock's drift off
`death_exit_rate()` — `mortality_weighted_net_worth_share`, **2.647%/yr**, the
NCHS 2022 life table against Distributional Financial Accounts net worth by age
— since Wave 2. One module, two death rates **8.3× apart**. The count is now the
second of those. It is the right rate on *heads* as well as on dollars because of
the module's own gains distribution: gains are spread in proportion to
`households × wealth × gain share`, which asserts that dollars die at a uniform
rate across the distribution, so within a slice the headcount rate **is** the
dollar rate. **The level is untouched** — still $196.2097B in 2025 — so the count
enters only as a divisor, and gains at death by DFA group are identical to twelve
significant figures before and after.

**Grading the rate by estate size was measured and rejected, and the direction is
the reason.** The wealthy are older, so they die at a *higher* rate, not a lower
one: head-weighted **1.6456%**, net-worth-weighted **2.6468%** (the shipped
parameter), size-graded at the top of the distribution **2.8400%**. Grading takes
the implied count above $12.92M to 38,908 where the uniform swap takes it to
36,262 — both further from IRS SOI's 7,194 estate-tax returns above that
threshold, not nearer. The two rejected rates ship as regenerable **CHECK-ONLY**
parameters (`crude_adult_mortality_rate`, `size_graded_tail_mortality_rate`) that
the loader refuses to read, with a test that fails if their ordering ever
reverses.

#### What such a proposal actually reaches

Every published realization-at-death proposal states reliefs. The module prices
the ones that bite on a base measured as *unrealized gains*, in this order, and
the per-donor exclusion is applied **after** all of them, because both Green
Books grant it against *"other* unrealized capital gains" (FY2022 report
pp. 62–63; FY2025 pp. 80–81):

| Relief | How it is priced | Source |
|---|---|---|
| Charitable bequests | The charitable deduction over the gross estate net of spousal bequests, by size of estate: **36.20%** at $50M+, 12.03% ($20–50M), 6.20% ($10–20M), 4.30% below $10M, and zero below SOI's smallest printed class | IRS SOI *Estate Tax Statistics* Table 1, filing year 2024 |
| Family-owned-business deferral | The active-business share of unrealized gain (72.3% at $10M+, 0.6% at the bottom), recaptured inside the window at the module's own realization hazard, `1 − (1−h)^(t+1)` | PW Table 8; the election is stated by both Green Books |
| §121 principal residence | `min(residence gain, $250,000)` per decedent, on PW Table 8's residence share of unrealized gain (100.1% below $250K of net worth, 3.6% at $10M+) | 26 U.S.C. §121(b)(1) |
| Rate response at death | `exp(−b·Δτ)` with the **persistent** coefficient only, divided by the lock-in wedge | Death cannot be retimed, so the transitory term has no place here |
| Charitable substitution | Taxing gains at death makes a charitable bequest cheaper by `τ·g` per dollar given, so the share rises by `(1 − τ·g)^(−ε_c)`, `ε_c = 1.617` | Bakija, Gale & Slemrod (2003), NBER WP 9661, Table 1 spec (a) — the *smallest* magnitude in their own table; their (d) is 2.142 and Joulfaian (2000) reports 0.74 |

**Two of the six stated reliefs remove nothing, and deducting them would be the
error rather than the fix.** Poterba & Weisbenner's own Table 8 note settles it:
*"Bonds, vehicles, and collectibles are assumed to have no accrued capital
gains. … It is assumed a decedent transfers his/her full estate to a surviving
spouse. Such inter-spousal transfers are not included in the estate totals
reported above."* So the tangible-personal-property share is carried at **0.0**
with the quotation attached and the marital-bequest share (24.4–34.7% of the
gross estate by size class) is carried purely as a magnitude cross-check;
neither is ever applied.

Whether the family-business deferral applies is a **design** switch, not a
behavioral parameter, and `GREEN_BOOK_DEATH_DESIGN_RULE` in
`fiscal_model/validation/core.py` sets it from the documents: a Treasury Green
Book proposal carries the reliefs its own volume states, and a budget option
carries only what its own text describes. **CBO's Option 51 states none** — its
whole text is *"capital gains would be taxed as if the decedent had sold the
asset at death"* — so `defer_family_business_gains` is off by default and off for
that row. The carve-outs and behavioral channels above are *not* design
switches: a tax-exempt donee, a statutory §121 exclusion and a price response
are properties of any constructive-realization regime, so Option 51 gets them.

#### How big each estate is

Every one of those reliefs is a function of estate size, and all three published
ladders are step functions. Until Wave 7 the module evaluated them at **five
class means**, so seven of their eighteen published rows were never read by any
scored case — including the whole $1M–$5M band both Green Book per-donor
exclusions sit in — and a per-decedent exclusion applied to a group mean was
itself a step function, removing a whole class at once when it moved from $1M to
$5M.

`CapitalGainsBaseline.decedent_classes` now integrates over a **piecewise-Pareto
size distribution of net worth at death**, fitted so that each Distributional
Financial Accounts percentile group's own published aggregate is reproduced
exactly, with the published wealth breakpoints of all three ladders forced in as
quadrature edges and each bin represented by its analytic conditional mean
(`DECEDENT_SLICES_PER_REGION = 200`; a convergence test pins that doubling the
count moves the ten-year death channel by less than half a percent). The
open-ended top class takes the index of the class below it, the convention
`pareto_tail_index` already applies to SOI's open-ended top AGI class. **The
level is untouched** — still Poterba & Weisbenner's flow — and only the shape
changed.

| Region | α | Threshold |
|---|--:|---|
| `s ≤ 0.01` (top 1%) | 1.526 | $61.01M at the 99.9th percentile, $13.50M at the 99th |
| `0.01 < s ≤ 0.10` | 1.470 | $2.818M at the 90th |
| `0.10 < s ≤ 0.50` | 0.813 | **not integrated** |

**The fit refuses below the top decile and says so twice.** The third region's
index comes back below one — a Pareto with no finite mean, which is what "these
aggregates are not a tail" looks like in arithmetic — and the median it implies,
$389,500, is 2.02× the Survey of Consumer Finances' published 2022 figure of
$192,700. The two groups below the top decile therefore keep the group means they
always had, which holds the death channel down.

#### What is not modeled

- **The *level* of the flow is now the coarsest thing left in the channel, and it
  is half of the ratio Wave C corrected.** The headcount was the other half and
  is fixed (above). `gains_at_death_share_of_net_worth` is
  `estate_flow_rate × gain_share_of_estates` — the **same** Poterba & Weisbenner
  dollar flow — and held against the module's own `death_exit_rate` it implies
  **0.372% of the accrued-gains stock** where the stock's death exit is priced at
  **2.647%**, a factor of **7.1**. Some of that gap is real and sourced: PW's
  flow already excludes inter-spousal transfers, which is the convention every
  realization-at-death proposal uses and which removes most of a first death.
  Nobody has measured how much. It matters because it points the **other way**
  from the headcount fix — CBO Option 51 under-predicts, by 43.9% today, so a larger
  level would close what the count opened — and because it is a level nobody may
  change by implication.
- **The decedent universe is an open question and two of its three candidates
  score better than the one in use.** PW's flow measures **non-spousal** estates,
  a universe *smaller* than all deaths, while the shipped rate puts 3,384,194
  decedents against roughly 3.09 million NCHS deaths, 9.5% over. The crude adult
  life-table rate (1.6619%) gives 2,124,898 and the crude all-age rate (1.2910%)
  gives 1,650,702; when they were tried they read Option 51 at 32.1% and 28.4% against
  35.5% for the shipped rate. **They are recorded and deliberately not taken** — picking the best of
  three would be fitting a parameter to a benchmark. Deciding which universe PW's
  flow describes needs a document, not a preference.
- **The $1M → $5M exclusion step now overshoots Treasury's own figure.** It was
  $82.26B at five class means (Wave 4), $85.02B on the fitted size distribution
  (Wave 7) and is **$9.40B** on the corrected headcount, against Treasury's
  **$33.4B**. Wave 7 had predicted that *doubling* the count would land on it;
  the authorised constant multiplies it by 8.3. Note also that $33.4B was never a
  like-for-like comparator — Treasury's two published rows sit on different
  windows on different baselines.
- **The SOI headcount check needs a unit before it is a check.** SOI Table 1
  counts **individual** decedents whose **gross estate** clears a threshold; the
  model counts **households** whose net worth clears the same number, and a
  married household at $13M usually produces two estates of roughly $6.5M,
  neither of which files. So a model count above SOI's is the expected sign, and
  the implied 36,262 above $12.92M against SOI's 7,194 is partly that gap.
- **Dispersion was not the cause of the exclusion-step gap, and Wave 7 disproved
  the hypothesis it was built to test.** `max(0, gain − E)` is convex in the
  gain, so a mean-preserving spread *raises* the taxable excess: replacing the
  five means with the fitted distribution moved the $1M → $5M step **82.26 →
  85.02**, further from Treasury's own $33.4B rather than nearer.
- **The 15-year installment election** both Green Books state is not modeled; no
  share of it is separately measurable in PW Table 8, and it would move both
  Green Book rows down.
- **The estate-tax deduction** for the capital gains tax paid at death — stated
  by both Green Books *and* by Option 51 — is not modeled either. It is an
  estate-tax interaction rather than a capital-gains one, worth roughly a tenth
  of the channel on SOI's taxable returns.
- **No lock-in unwind.** Constructive realization at death removes the incentive
  to hold appreciated assets and so raises lifetime realizations; the module
  reaches that channel only through a coefficient a zero rate change leaves
  inert, which is why Option 51 gets none of it.
- **The death rate does not vary with wealth.** One mortality-weighted exit rate
  is applied across every wealth group.

---

## When the Money Arrives

People owe income tax for a calendar year. The government's year ends on September 30. Part of a
year's tax is withheld or paid while the year runs, and the rest is settled by April 15 of the next
one. So a fiscal year holds part of its own tax year and the rest of the one before.

The calculator works out tax years. The last step of a score moves the money to the fiscal years it
arrives in (`fiscal_model/receipts_timing.py`).

| What changes | Share that arrives in its own fiscal year | Where the share comes from |
|---|--:|---|
| Rates, brackets, the standard deduction, a limit on the tax, a surtax on income other than gains | 70% | Joint Committee on Taxation, [JCX-67-17](https://www.jct.gov/getattachment/2f1d880c-ca26-429d-9044-63ac084d07cd/x-67-17-5053.pdf), rows A.1 to A.3 |
| Itemized deductions | 60% | the same table, row D.1 |
| A child credit claimed on the return | 47% | the same table, row C.1 |
| The individual AMT | 30%, and 10% in the first year of a change | the same table, row G |
| Capital gains and dividends, and a surtax on them | 45% | CBO's [letter of February 23, 2006](https://corpora.tika.apache.org/base/docs/govdocs1/145/145858.pdf), with the tax on gains by calendar year beside the receipts by fiscal year, 1990 to 2005 |
| Credits that are mostly refunded | 10% | Tax Policy Center, [methodology](https://taxpolicycenter.org/resources/tpcs-methodology-model-revenue-estimates) |
| Gains taxed at death | 0% | the last return is due on April 15 of the next year: IRS [Publication 559](https://www.irs.gov/pub/irs-prior/p559--2025.pdf), p. 5 |
| A credit paid every month from January | 75% | nine of the calendar year's twelve months are in the fiscal year |
| Social Security tax on pay above the maximum | 57.6% | pay taken to be even over the year, and the Social Security Administration's [table of workers by pay](https://www.ssa.gov/cgi-bin/netcomp.cgi?year=2025) ([how](#changes-to-the-taxable-maximum-and-a-tax-above-a-threshold)) |
| Social Security tax on pay below the maximum | 78.5% | the same, since three quarters of all pay is paid by the end of September |

**The first five shares are computed and not typed.** JCX-67-17 is the Joint Committee's estimate
of the 2017 tax law, year by year. Most of that law ended after 2025, so fiscal 2026 holds only what
tax year 2025 still brings. That amount beside the one for fiscal 2025 gives the split. The share for
gains is the one that fits CBO's sixteen years best. The amounts are in
`fiscal_model/data_files/receipts_timing/`.

**What it does to a score.** A tax that starts on January 1, 2026 brings in nine whole tax years and
part of the tenth by September 2035. For a change of rates that is 70% of the tenth year, and for a
tax on gains 45%. The rest arrives after the ten years and is not in the score. When a proposal
extends a law that was in force the year before, the first fiscal year also holds the rest of that
older year, which is taken to be as large as the first one scored.

**The response moves with the tax.** Each part of a proposal moves with its own share, before and
after people respond. What people do a year early is described with
[capital gains](#capital-gains-realizations-elasticity).

**What skips this step.**

- Amounts that are for fiscal years already: the parts of the 2017 tax law, the premium credits and
  the investment tax on active owners' profits.
- The Joint Committee's yearly cost of a tax break, which is for a fiscal year too. A change to it
  that begins in January loses part of the first year only.
- Methods with a timing of their own: the four deductions of the 2025 law, the employer health limit,
  estates, a new payroll tax on all wages, the taxes on companies, tariffs, drugs and IRS money. Their
  chapters say how.
- An amount that somebody types in. It keeps its years.

**A comparison uses the years of its document.** CBO, the Joint Committee, the Treasury and Penn
Wharton print fiscal years, and so does the Tax Policy Center for the American Family Act. Tax
Foundation prints calendar years, so its rows count whole tax years.

**A check.** CBO's 2024 option to end the deduction for state and local taxes is given year by year.
For fiscal 2025 and 2026 together CBO has $98B and the calculator $115B. After that every year is
within 2%. So the shares hold once a change has settled in, and may bring the first money in too soon.

Until December 2026 a score counted a whole tax year in the fiscal year of the same number. The
[lane record](../planning/lanes/REVIEW_income_tax_timing.md) lists what the change did to every page
and every comparison.

## Dynamic Scoring

### When to Use Dynamic Scoring

House rules call for estimates of certain legislation to include the revenue effect of
changes in the economy
([Joint Committee on Taxation, January 2017](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf)).
Otherwise the official score of a bill is the conventional one. The calculator keeps the
conventional score as the headline everywhere and offers a view with economic feedback beside
it. The code calls it the dynamic view.

### One Calculation on Every Surface

The website, the API and the Ask assistant all run `fiscal_model/dynamic_view.py`, which works
through responses that CBO has published, as described below. It is not CBO's model, and CBO has
not looked at it. The older Streamlit app runs the model its ⚙ setting names: this one by default,
or a simple multiplier. The headline stays the conventional score. The total beside it is the
conventional score − revenue feedback + interest on the existing debt + interest on the added debt.

**An example.** Take 2.6 points more on income above \$400,000, over the website's FY2026–2035
window. The conventional score is **-\$513.5B**. The dynamic view gives **-\$624.8B**: lower output
costs \$54.2B of revenue, lower interest rates save \$67.4B on the debt that is there anyway, and
the smaller debt saves \$98.1B of interest.

In the Python library, score the policy and then call `run_dynamic_view(policy, result)`. Until
December 2026 the library had a second engine for this, `EconomicModel`, behind
`score_policy(dynamic=True)`. Its multipliers and elasticities were round figures of its own, it
counted no interest, and it gave other answers than the site, which stopped using it in
September 2026. That call now stops with a message that names the view.
[`planning/ROUTE_TO_9.md`](../planning/ROUTE_TO_9.md) records what the two engines returned.

Until December 2026 the dynamic view was a small set of formulas set to resemble the Federal
Reserve's FRB/US model (`FRBUSAdapterLite`). Most of its numbers had no source, nobody worked
more or less in it, and higher interest rates cost nothing on the debt that was there anyway
(`ERR-2026-045`). The rest of this chapter describes the calculation that replaced it. The plan,
with the ranges written down before the first run, is
[`planning/lanes/REVIEW_economic_feedback.md`](../planning/lanes/REVIEW_economic_feedback.md).

### The Five Steps

The view takes the yearly score of a proposal and works through five steps by fiscal quarter, in
`fiscal_model/economic_feedback.py`. Every number in the steps is one that CBO printed, or comes
out of its data files. `data_files/economic_feedback/published_responses.csv` has each printed
number with its document and page. The main documents are CBO's description of its methods
([working paper 2026-01](https://www.cbo.gov/system/files/2026-02/61257-KeyMethods.pdf)), its
estimate of how the 2025 law changes work
([working paper 2026-06](https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf)) and its
rules of thumb of April 2026
([publication 62257](https://cbo.gov/system/files/2026-04/62257-Rules-of-Thumb.pdf)).

```
                 ┌──▶ 1 demand ────────────────────┐
yearly score ────┼──▶ 2 work ──────────────────────┼──▶ output ──▶ 5 revenue feedback
                 └──▶ debt ──▶ 3 interest ──▶ 4 capital ┘
                                rates    └──▶ 5 interest on the existing and on the added debt
```

Debt moves interest rates and interest rates move the debt, so steps 3 to 5 are repeated until the
10-year rate stands still.

### Demand

The part of the money that is spent on goods and services moves output for a few years.

| Whose money | Part that is spent | Where CBO gives it |
|---|--:|---|
| Goods and services the government buys | 1.00 | working paper 2026-01, pp. 6 and 12 |
| Households in the lowest, middle and top third by income | 0.85, 0.40 and 0.29 | the same, p. 9 |
| A change for people of every income | 0.42 | the same, p. 12: the middle of 0.32 to 0.51 for all the tax changes and transfers of the 2025 law |
| Benefits and subsidies | 0.70 | [on the spending caps of 2023](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), p. 9 |
| Help with insurance premiums | 0.87 | working paper 2026-01, p. 13 |
| Payments to health providers | 0.30 | the same, p. 13 |

Where the calculator can work out every household's tax, the share comes from the third of
households whose taxes change. Every other page takes a row of the table
(`household_response.kind_of_money`). Which row fits a page is a choice made here: taxes on
companies, estates and gains take the row of the top third, the four temporary deductions of the
2025 law that of the middle third, and a change that reaches people of every income the 0.42.

One dollar of demand adds \$0.97 to output in the quarter it is spent, and \$0.23 and \$0.03 in the
next two. Over the five quarters after that it takes away between \$0.08 and \$0.18 in each,
because the Federal Reserve raises interest rates and output goes back to its potential (table 1 on
p. 7). CBO counts these effects in full in the first two years, then at 75%, 50% and 25%, and not
at all after the fifth (p. 8). A dollar spent once, in the first year, adds \$1.13 to output in that
year and takes away \$0.33 and \$0.27 in the two after it. A dollar spent every year adds \$1.13,
\$0.81, \$0.34, \$0.28 and \$0.16 in years one to five.

### Work

People work more when they keep more of one more dollar of pay, and a little less when their
income after tax goes up. With the pay of each group as its weight:

```
kept      = 1 − federal income tax on one more dollar of pay
hours_pct = response × 100 × (kept_after / kept − 1) − 0.05 × change in income after tax, in percent
```

The response is 0.31 for main earners in the lowest tenth by earnings and falls to 0.22 from the
seventh tenth on. For second earners it is 0.32 (working paper 2026-06, table 1 on p. 19). People
get to their new hours over three years, a third in each. One percent more hours is 0.6% more
output, and three quarters of the added hours come from people who join the workforce (working paper
2026-01, pp. 15 and 16).

- **Pages with a change in work.** Eighteen pages have a law that the calculator can run on its
  [household file](#the-household-file), and for four pages on Social Security taxes it works out
  the tax person by person. A payroll tax is measured on the same base, what is left after income
  tax, and the part that employers pay lowers wages.
- **The two pages that extend the whole 2017 law** take CBO's own number, 0.45% of hours
  ([December 2024](https://cbo.gov/system/files/2024-12/60986-Expiring-Provisions-2017-Tax-Act.pdf),
  slide 11).
- **Every other page has no change in work.** That does not say that nobody would work more or
  less. It says that this calculation does not know. State taxes and benefits that shrink with
  income are left out everywhere.

**A check.** CBO prints what the 2025 law does to the tax on one more dollar of pay (2.7 points
less) and to the average tax rate (2.0 points less). Put through this step, with the calculator's
own tax rates before the change, they give 0.60% more hours on average over 2025–2034. CBO has
0.56% (working paper 2026-06, pp. 6 and 7).

### Interest Rates

```
normal_rate  = 0.015 × added debt in percent of GDP + 0.07 × hours_pct
funds_rate   moves a fifth of the way toward (normal_rate − change in unemployment) in a quarter
bill_rate    = 0.935 × funds_rate
ten_year     = average of the bill rate over the next ten years + 0.005 × added debt in percent of GDP
unemployment = −0.66 × output from demand, in percent
```

All but two of these are in working paper 2026-01, pp. 26 to 29. The 0.07 is CBO's rule of thumb on
the labor force. The 0.66 is the line through zero that fits CBO's own gaps in output and
unemployment best, for 1965 to 2019 (`scripts/build_feedback_inputs.py`).

### Capital

Private investment falls by 4.6% for each point on the 10-year rate (p. 30). Each year the stock of
capital covers 6.8% of its distance to the new investment, which is what wears out (5.0%) and what
growth asks for (1.8%). One percent less capital is 0.4% less output (p. 15).

A change in the corporate tax rate, and one in the
[write-off of equipment](#writing-off-new-equipment-at-once), also change what capital costs its
owners. That channel is added to this step
(`fiscal_model/supply_channel.py`,
[`planning/lanes/SUPPLY_corporate_capital_channel.md`](../planning/lanes/SUPPLY_corporate_capital_channel.md)).
For the write-off only the property that qualifies moves. Without the write-off it would cost 1.7%
more to use for corporations and 2.5% more for other owners, and output would be 0.13% lower
in 2035.

### Revenue Feedback and Interest

```
revenue_feedback          = 0.174 × change in output, in dollars
interest_on_existing_debt = change in interest rates × share of the debt that pays the new rate × the debt CBO projects
interest_on_added_debt    = 3.8% a year on the added debt, with interest on the interest

dynamic_total = conventional − revenue_feedback + interest_on_existing_debt + interest_on_added_debt
```

- **17.4 cents a dollar.** CBO's rules of thumb say what a smaller labor force and slower
  productivity take from output, revenue and the benefits that move with wages. The first gives 16.6
  cents and the second 18.3. The view uses the middle.
- **The debt that is there anyway.** Only debt that is refinanced or new pays a changed rate. By
  CBO's table on higher interest rates that is 19% of the debt in the first year, 69% in the fifth
  and 87% in the tenth. The rate is the middle between the 3-month bill and the 10-year note.
- **3.8%** is what CBO's own scenarios of higher and lower spending pay on the debt they add.

### Tariffs: CBO's Own Estimate

CBO has published what the tariffs of 2025 do to the economy
([June 2025](https://www.cbo.gov/system/files/2025-06/61389-Tariff-Effects.pdf)): output is 0.6% lower
in 2035, and the smaller economy takes back \$300B of the \$2.5 trillion that the tariffs save before
interest. The ten tariff pages take both in proportion to what a tariff raises, in place of the
steps up to capital. The \$300B already hold the change in interest on the existing debt, so that
line is zero. CBO gives no number for jobs, hours or interest rates, and the pages leave them blank.

### Beside Three Estimates by CBO

CBO has published what three laws do to the economy and what that does to the budget. The table sets
the steps beside them (`fiscal_model/validation/feedback_checks.py`). Each check starts from CBO's
own score of the law, and for the two tax laws from CBO's own change in work, so it says nothing
about the calculator's scores or about the step on work.

| Law | What | CBO | The view |
|---|---|--:|--:|
| [The 2025 tax and spending law, as the House passed it](https://www.cbo.gov/system/files/2025-06/hr0001-dynamic-estimate.pdf), 2025 to 2034 | What the changed economy returns to the budget | \$85B | \$232B |
|  | Interest on the debt that is there anyway | \$441B | \$448B |
|  | Added to the deficit by both | \$356B | \$216B |
|  | Real GDP, average change | 0.5% | 0.4% |
|  | 10-year interest rate, average change | 0.14 points | 0.17 points |
| [The 2017 tax law](https://www.cbo.gov/sites/default/files/115th-congress-2017-2018/reports/53651-outlook-appendixb.pdf), 2018 to 2028 | What the changed economy returns to the budget | \$571B | \$365B |
|  | Interest, less what the smaller deficit saves | \$110B | \$222B |
|  | Added to the deficit by both | -\$461B | -\$143B |
|  | Real GDP, average change | 0.7% | 0.8% |
|  | 10-year interest rate, average change of the first five years | 0.22 points | 0.16 points |
| [The spending caps of 2023](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), 2024 to 2033 | What the changed economy returns to the budget | -\$13B | -\$52B |
|  | Interest, less what the smaller return costs | -\$255B | -\$472B |
|  | Added to the deficit by both | -\$242B | -\$420B |
|  | Real GDP in 2024 | -0.5% | -0.5% |
|  | Real GDP in 2033 | 0.2% | 0.2% |

The sign is right for all three laws. The size is not. The view makes interest about twice as large
as CBO did for the two older laws, and it returns more to the budget than CBO has for the 2025 law
and less for the 2017 law. No error was found behind these gaps, and no step was changed because of
them. They are not part of the averages in [VALIDATION.md](VALIDATION.md).

### What the View Leaves Out

- **Work on most pages**, as said above, and everything that benefits do to work.
- **Prices.** They stay as CBO projects them.
- **What public investment adds to productivity.** A dollar for roads counts as any other purchase.
- **What people do before the first money moves**, because they expect the change.

### Production Function

```
%ΔGDP = labor_share × %ΔLabor + capital_share × %ΔCapital + ΔTFP
# labor_share = 0.65, capital_share = 0.35 (BLS)
```

The channel for companies' own capital uses the 0.35 capital share from this function. The step on
capital above uses CBO's 0.4.

### Fields of the Answer

`run_dynamic_view` returns a `MacroResult`. For a tariff the fields that CBO's estimate does not
give are not a number.

| Field | Description | Units |
|-------|-------------|-------|
| `gdp_level_pct` | GDP change from baseline | % |
| `gdp_from_demand_pct`, `gdp_from_work_pct`, `gdp_from_capital_pct` | The parts of it from the steps on demand, work and capital | % |
| `gdp_growth_ppts` | Change in growth rate | ppts |
| `hours_pct` | Change in hours worked | % |
| `investment_pct`, `capital_stock_pct` | Change in private investment and in the stock of capital | % |
| `employment_change_millions` | Employment change | millions |
| `unemployment_rate_ppts` | Unemployment rate change | ppts |
| `short_rate_ppts` | Federal funds rate change | ppts |
| `long_rate_ppts` | 10-year Treasury change | ppts |
| `revenue_feedback_billions` | What the changed economy brings the budget | \$B |
| `supply_revenue_feedback_billions` | The part of it from companies' own capital | \$B |
| `interest_on_existing_debt_billions` | Interest on the debt that is there anyway | \$B |
| `interest_cost_billions` | Interest on the added debt | \$B |
| `cumulative_gdp_effect` | Total GDP %-years over horizon | %-years |
| `cumulative_revenue_feedback` | Total revenue feedback | \$B |
| `net_budget_effect` | Revenue feedback less both amounts of interest | \$B |

---

## Distributional Analysis

The `DistributionalEngine` splits a tax change across income groups. The site's
"Who pays" tables put that split on the score's own dollars.

### How a "Who pays" Table Is Made

The rules were fixed in advance in
[`planning/lanes/REVIEW_who_pays_tables.md`](../planning/lanes/REVIEW_who_pays_tables.md)
and [`planning/lanes/REVIEW_distribution_sources.md`](../planning/lanes/REVIEW_distribution_sources.md).

1. **Two laws.** A table is the tax bill under the proposal less the bill under
   the law its score starts from. `fiscal_model/distribution_laws.py` names both.
   Repealing the SALT cap, for example, compares no cap with the cap in law that
   year ($40,400 in 2026).
2. **One split, with a source.** Every split is one of three kinds. A proposal
   that fits none of them has no table, and its page says why.
   - *Published.* Extending the whole 2017 law uses the Treasury's table. The
     version without the SALT cap adds the Joint Committee on Taxation's table for
     ending that cap. A corporate rate change uses the Joint Committee's. These
     pages keep the source's own income groups and link to it. The figures are in
     `fiscal_model/data_files/distribution/` and are read by
     `fiscal_model/published_distributions.py`.
   - *Calculated return by return* on the household file (Census CPS records
     adjusted to IRS totals for 2023): income tax rates, surtaxes, capital gains
     rates, the child credit, the EITC, SALT, and
     [payroll taxes and the investment tax on active owners](#pay-by-income-class).
   - *Shared out by IRS income class* for 2022: the four temporary deductions and
     the 28 percent limit on charitable deductions.
3. **The score's dollars.** One factor multiplies every group so that the table
   adds up to the score's effect in one fiscal year, before any behavioral
   response. Shares do not change. No factor is applied when some groups gain
   while others lose, or when the two totals have opposite signs, and the page
   says so.
4. **The year** is the first fiscal year whose effect is at least 90% of the next
   year's. That is the last year of the window for a change still phasing in.
5. **Averages** divide by every family in the group, whether or not it files a return, or by
   every return where the table rests on IRS classes. Families and incomes are
   carried to the table's year with CBO's projections. Income cutoffs stay in the
   dollars of the income year. A threshold that a bill fixes in dollars is divided by
   the growth of income per return, so the $1 million of the Millionaires Surtax Act
   is about $816,000 in the household file's 2023 incomes. For the
   [limit on what people owe](#a-limit-on-the-tax-people-owe), the brackets, the standard
   deduction, the child credit and the limit itself are divided in the same way, because it
   matters how close each family is to all of them.
6. **Counts** of who pays more or less appear only where families are counted one
   by one.

Six published tables test the calculated split
([VALIDATION.md](VALIDATION.md#distributional-validation)). The dollars are the
score's, and the revenue comparisons test those.

### Income Group Definitions

| Group Type | Brackets | Usage |
|------------|----------|-------|
| Quintile, decile | Equal numbers of returns, cut on adjusted gross income | The site |
| JCT Dollar | Fixed income ranges, from under $10K to $1M and over | The site |
| Fixed-dollar quintile | $35,000, $65,000, $105,000 and $170,000 | The archived Streamlit app |
| Custom | User-defined | Targeted analysis |

### Distributional Metrics

For each income group:
1. **Average Tax Change** ($): Dollars per return, over every return in the group
2. **Tax Change as % of Income**: The same dollars over the group's after-tax income
3. **Share of Total Change**: Group's portion of the year's tax change
4. **Winners/Losers**: Fraction with a tax increase or decrease, where it is counted
5. **Effective Tax Rate**: Income tax over adjusted gross income, before and after

### Policy-Specific Handlers

| Policy Type | Distribution Logic |
|-------------|-------------------|
| `TaxPolicy` | Household file: the added rate on ordinary income, or on all taxable income or AGI where the score uses that base |
| `CapitalGainsPolicy` | Household file: the added rate on gains and dividends stacked above the threshold. No table for a tax on gains at death |
| `TaxCreditPolicy` | Household file: credit phase-in and phase-out, return by return. The 2021 child credit and the 2021 credit for workers without children use their scores' own families, counted as families, with no tax rates |
| `TCJAExtensionPolicy` | Whole law: the Treasury's table of January 2025, plus the Joint Committee's of June 2019 where the SALT cap ends. Rates only runs on the household file |
| `TaxExpenditurePolicy` | SALT on the household file. A limit on the rate a deduction is worth: what each IRS income class deducts, times how far its tax rate is above the limit. No table for any other tax break |
| `CorporateTaxPolicy` | The Joint Committee's table of August 2021 for a 28 percent rate, effect in 2031 |
| `PayrollTaxPolicy` | Household file: the change of the rate on each person's pay, with the file weighted to the [IRS's counts of pay](#pay-by-income-class). For the investment tax on active owners, the profits of S corporations. No table for covering state and local workers |

### Pay by Income Class

A payroll tax is owed on one person's pay, and a table groups families by income. The
household file has both, but it has too much pay at high incomes, because business income
and pensions are missing there. Above $1.5 million its wages are 1.6 to 2.7 times the
IRS's. So for these tables alone `fiscal_model/pay_by_income.py` weights the file's returns
again. In every class of income up to $1.5 million the weights change as little as they can
until the class has

- the couples, the other returns and the total income it had before,
- the returns with wages and their wages that the IRS counted for 2023 (Publication 1304,
  [table 1.4](https://www.irs.gov/pub/irs-soi/23in14ar.xls), read from
  [PolicyEngine's public copy](https://github.com/PolicyEngine/policyengine-us-data)),
- the IRS's self-employment tax (table 3.3 of the same report), and
- from $200,000 up, the returns that owe the extra 0.9% for Medicare and the pay it is taken
  from (the same table).

Above $1.5 million the file's records are made up from IRS counts. There the pay itself is
set, by one factor for each class. In the two classes below $10,000 the wages are left out.
Many of them belong to people whose business lost money, and the survey has ten such returns.

**Pay** is wages, plus what a worker puts into a retirement plan before tax
([CRS IF13363](https://www.everycrsreport.com/reports/IF13363.html), table 2, up to the
limit of $22,500), plus 92.35% of self-employment earnings. Each person owes the change of
the rate on the pay between the limits that the score uses for the table's year. The limits
are carried back to 2023 with the average wage.

**The investment tax on active owners.** In each class as many returns have profits from an S
corporation as the IRS counts, all of the class's average amount. The tax is owed as far as
income is above $200,000, or $250,000 for a couple.

These are assumptions:

- Workers bear both halves of the payroll tax.
- In a couple, the partner with lower wages is the one who is self-employed. In the Census
  survey behind the file that partner has 51% of couples' self-employment earnings, and 35%
  belong to couples with equal wages.
- The workers of a class put in the same share of their wages.
- Partners are spread like the owners of S corporations. The Treasury found that those owners
  had 81% of the income in question in 2013
  ([table A](https://home.treasury.gov/system/files/131/NIIT-SECA-Coverage.pdf)).

With these weights 11.0 million people are paid more than the $160,200 maximum of 2023, and
$1,889 billion of pay is above it. Social Security counts 10.9 million wage earners and $2,002
billion, with $304 billion that self-employed people earned. No part of that sets a weight.
[Two published tables](VALIDATION.md#distributional-validation) are compared with the result.

Until December 28, 2026 the tables took wages to be 70% of income in every class and an average
return to be one earner. That put 73% of the tax from ending the maximum on returns above $1
million, where this puts 44%
([plan and outcome](../planning/lanes/REVIEW_who_pays_payroll.md), `ERR-2026-048`).

### Corporate Tax Incidence

The calculator has no incidence assumption of its own. A corporate rate change is
split with the shares the Joint Committee on Taxation published for a 28 percent
rate ([memorandum of August 3, 2021](https://www.finance.senate.gov/imo/media/doc/jct_analysis_on_corporate_tax_increase.pdf),
Table 4). The shares are for 2031, when part of the tax falls on workers. For 2022
the Joint Committee puts all of it on owners of capital, because pay has not had
time to change. Returns above $1 million bear 23.1% of the tax in 2031 and 31.6%
in 2022. The Joint Committee has no table for a rate cut, so a cut uses the same
shares.

### Who-Pays Labels on Build

A fixed rule picks Build's starting packages from labels on each proposal, and one of
them says who pays. `scripts/derive_policy_tags.py` writes it by comparing two shares:

- the highest-income fifth's share of the proposal's cost, or of its gain;
- the same fifth's share of all income after taxes, which is what a proportional tax
  would put on it.

A cost is *progressive* when the first share is at least 5 points above the second,
*strongly progressive* at 25 points, and *regressive* at 5 points below. For a gain the
signs turn around. The 5 and the 25 are choices and have no source.

Both shares have to count the same people, so the second depends on where the first
comes from:

| Source of the first share | The fifth's share of after-tax income |
|---|---|
| The calculator's own "Who pays" table, which counts tax returns | 59% to 61%, from the same table |
| A table or study of families or tax returns | 56% ([Treasury, January 2025](https://home.treasury.gov/system/files/131/The-Cost-and-Distribution-of-Extending-Expiring-Provisions-of-TCJA-01102025.pdf), Table 2) |
| Figures on households from CBO or the Bureau of Labor Statistics | 48% ([CBO, 2019](https://www.cbo.gov/publication/58353), Exhibit 21) |

A proposal with no table by fifth takes a published share for its kind of tax:

| Kind of tax | The top fifth's share | Source |
|---|--:|---|
| Corporate and foreign income | 71% | [Joint Committee on Taxation, August 2021](https://www.finance.senate.gov/imo/media/doc/jct_analysis_on_corporate_tax_increase.pdf) |
| Estate | 90% | [Tax Policy Center](https://taxpolicycenter.org/briefing-book/who-pays-estate-tax), for the top tenth in 2023 |
| Tariffs and carbon taxes | 38.6% | [Bureau of Labor Statistics](https://www.bls.gov/cex/tables/calendar-year/aggregate-group-share/cu-income-quintiles-before-taxes-2022.pdf), household spending in 2022 |
| Clean-energy credits | 60% | [Borenstein and Davis](https://nber.org/system/files/working_papers/w32688/w32688.pdf), credits claimed by households from 2006 to 2021 |
| Premium tax credits | 5.6% | [CBO](https://www.cbo.gov/system/files/2021-10/57413-TaxExpenditures.pdf), 2019 |
| The limit on employer health insurance | 44% | The same CBO report |
| Gains at death | 56% | The same CBO report |
| Money for the IRS | 85% | An assumption |

The individual AMT and drug prices carry no such label. The labels on CBO's spending
options, and on ending the mortgage interest and SALT deductions, are set by hand, each
with its reason in the code. `tests/test_policy_tags_current.py` derives every other
label again on each run and fails when the committed file is out of date. The plan and
its result are in
[`planning/lanes/REVIEW_values_labels.md`](../planning/lanes/REVIEW_values_labels.md).

---

## Microsimulation Engine

`MicroTaxCalculator` (`fiscal_model/microsim/engine.py`) works out the federal income tax of
every return in a file, once under one set of rules and once under another. It is behind the
"Who pays" tables for income tax rates, surtaxes, credits and the SALT cap, the scores of the
child credit and childless earned income credit proposals, and most of the overlaps that
Build measures.

It calculates:

- ordinary tax brackets, and the lower rates on capital gains and dividends (all dividends
  count as qualified);
- the standard deduction or itemized deductions, whichever is larger, with the SALT cap. The
  standard one has the additions for people of 65 or over and the lower limit for the return of
  somebody else's dependent;
- the alternative minimum tax, with its exemption, phase-out and two rates;
- the child tax credit with its refundable part, and the earned income tax credit;
- the 3.8% net investment income tax.

It leaves out payroll taxes, the deduction for pass-through business income, the temporary
deductions for tips, overtime, car loans and people 65 and over, and the $500 credit for
other dependents.

### Inputs

The engine reads a `DataFrame` with one row per tax return:

| Column | Description |
|--------|-------------|
| `agi` | Adjusted gross income |
| `wages`, `self_employment` | Earnings, which both credits use |
| `married`, `head_of_household` | 1 for a joint return, 1 for a head of household. Neither means a single filer |
| `claimed` | 1 for the own return of somebody else's dependent |
| `children` | Children under 17 |
| `weight` | How many returns the row stands for |
| `age_head`, `age_spouse` | Ages of the filer and the spouse |
| `student_head`, `student_spouse` | 1 for somebody enrolled full time at a school or college |
| `capital_gains`, `dividend_income` | Income taxed at the lower rates |
| `investment_income` | Income the net investment income tax can reach |
| `itemized_deductions` | Itemized deductions, with state and local taxes before the cap |
| `state_and_local_taxes` | The part the SALT cap applies to |
| `dependents_under_6`, `dependents_6_to_16`, `dependents_age_17`, `dependents_age_18`, `dependents_19_and_over` | Children by age, because the two credits have different age limits. The last are full-time students to 23 and disabled children |

### The Household File

The file behind the "Who pays" tables and the credit proposals comes from the Census Bureau's
Annual Social and Economic Supplement of March 2024, which asks about 2023 incomes. It was built
anew on December 27, 2026 ([lane record](../planning/lanes/REVIEW_household_file.md)).

- **Tax returns** (`microsim/tax_units.py`). The survey asks households, and a return belongs to
  a filer, a spouse and their dependents. CBO publishes
  [the programs](https://github.com/US-CBO/CPS-tax-filing-units) that sort the one into the other,
  and the file follows their rules. It finds as many people of each kind as CBO does, at each of
  the four stages that CBO counts. Dependents with income of their own have a return too.
- **Heads of household.** The law asks that they pay more than half the cost of the home. So an
  unmarried person with a dependent files as one only if nobody in the household has more money.
  CBO's programs count everyone unmarried with a dependent. The survey has 15.3 million heads of
  household this way and 20.1 million by CBO's rule. The match to tax returns below brings them to
  21.5 million, and the IRS counts 21.6 million.
- **Income** has every kind that the survey asks about: wages, self-employment and farms,
  interest, dividends, capital gains, pensions and withdrawals from retirement accounts,
  unemployment benefits, rent and alimony, and the taxable part of Social Security.
- **High incomes** (`microsim/top_tail.py`). The survey misses most incomes above $1.5 million,
  so the IRS's returns above that line are added class by class, with the IRS's share of capital
  gains.
- **Who files** (`microsim/population.py`). Whoever the law asks for a return files one, and so
  does everybody with wages. Below $25,000 that gives fewer returns than the IRS has, so part of
  the other people with income there file too. The weights are then set to the IRS's returns and
  income of 2023, by class of income and filing status (`microsim/soi_calibration.py`). That makes
  158.4 million returns. The IRS's 2.2 million returns without income, most of them with a business
  loss, are left out.
- **Returns with children** ([lane record](../planning/lanes/REVIEW_children_on_returns.md)). The
  same weights also meet two more numbers of the IRS's Table 3.3 in each class: how many returns
  take a child credit off their tax and how many are paid a part of it. Without them the file had
  4.7 million returns with a refund of the credit below $25,000 of income, and the IRS has 7.4
  million. No dollar amount of a credit sets a weight.
- **Families that file nothing** stay in, 25.0 million of them. They keep the survey's weight, but
  those with children stay only as far as CBO's number of children goes, once the children on
  returns are counted.
- **Deductions** (`microsim/salt_imputation.py`). The survey does not ask about them. Each return
  above $15,000 draws its state and local taxes and its other deductions, as shares of income, from
  the distributions behind the [SALT cap](#salt-cap) pages for its income class and filing status.
  The IRS's figures by state count for a part of the spread. Gifts stop at 60% of a return's
  income, the law's limit, and the rest of the class deducts that much more.

**What it gets right and wrong**, beside the IRS's tables and CBO's income amounts for 2023:

| | Household file | Published |
|---|--:|--:|
| Returns that itemize, above $15,000 of income | 15.2 million | 14.9 million |
| Adjusted gross income | $15.4T | $15.3T |
| Wages | $11.8T | $10.3T |
| Pensions and withdrawals from retirement accounts | $0.9T | $1.4T |
| Business income, partnerships included | $0.6T | $1.7T |

So incomes add up to the right total in every class, but too much of them is wages. People report
too little of their pensions and business income to the survey, and the match makes up for it with
the income that is there.

**Beside what the IRS paid to families.** The child credit of 2021 went to nearly every family with
a child, whatever the family earned, as some proposals would have it again. It is worked out here
the way the pages work out a proposal, with every family that qualifies taken to claim it, the
number of children that CBO counts for 2021, and the file's incomes of 2023 taken back two years.
The credits of 2023 are the ones of the file's own year (`validation/household_checks.py`).

| $ billions | Household file | IRS |
|---|--:|--:|
| **Child credit of 2021**, payments in advance included | 218.7 | 211.8 |
| Income under $15,000 | 27.9 | 26.1 |
| $15,000 to $30,000 | 39.6 | 37.7 |
| $30,000 to $50,000 | 40.7 | 41.7 |
| $50,000 to $100,000 | 56.6 | 53.6 |
| $100,000 to $200,000 | 42.1 | 41.0 |
| $200,000 to $250,000 | 4.9 | 4.8 |
| $250,000 and more | 6.8 | 6.9 |
| **Child credit of 2023** | 122.7 | 119.0 |
| Taken off the tax | 90.1 | 84.4 |
| Paid out | 32.6 | 34.5 |
| **Earned income credit of 2023** | 68.3 | 66.3 |
| No children | 1.9 | 2.5 |
| One child | 22.9 | 23.4 |
| Two children | 24.8 | 24.9 |
| Three or more | 18.6 | 15.5 |

The IRS's figures are its [preliminary data for 2021](https://www.irs.gov/pub/irs-soi/soi-a-inpre-id2303.pdf),
table 1, its Table 3.3 for 2023, and its Table 2.5 as the
[Congressional Research Service](https://www.everycrsreport.com/files/2026-09-14_R43805_98db5efec04e335c27966dc3c98d56cdc45fc1ee.html)
prints it. These dollars set no weight. They are not a blind test either, because they were known
when the method was chosen. Three things are still off. Families with three children or more get
20% too much of the earned income credit, and workers without children get 22% too little. The file
also has 3.8 million children of 17, where CBO counts 4.4 million. A score of a child credit is not
touched by that last one, because it sets each age band to CBO's number.

### Outputs

For each return: tax before credits, the minimum tax, the child credit, the earned income
credit, the net investment income tax, final tax and the effective rate. Final tax is the
higher of regular tax and the minimum tax, less the credits, plus the net investment income
tax. Refundable credits can make it negative.

### 2025 Parameters Built In

- Brackets: 10%, 12%, 22%, 24%, 32%, 35% and 37%, at the 2025 thresholds
- Standard deduction: $15,000 single and $30,000 joint, the 2025 amounts before the July 2025
  tax law raised them to $15,750 and $31,500
- SALT cap: $10,000 unless the caller sets another. The "Who pays" tables pass the cap of the
  year they show ($40,400 in 2026)
- AMT exemption: $88,100 single and $137,000 joint, phased out at 25 cents per dollar of
  income above $626,350 and $1,252,700
- Child credit: $2,000 per child, up to $1,700 of it refundable, phased out at 5 cents per
  dollar above $200,000 single and $400,000 joint. The July 2025 law made it $2,200
- Earned income credit: the schedule for tax year 2024 ([below](#earned-income-tax-credit))
- Net investment income tax: 3.8% above $200,000 single and $250,000 joint

Both laws in a comparison use these amounts, except where the proposal or the law it starts
from sets others. The two credit proposals that are scored against today's law replace the
credit amounts with CBO's for each year.

### State Extension

`FederalStateCalculator` (`fiscal_model/models/state/calculator.py`) layers state income tax on top of the federal calculation. State taxable income starts from federal AGI, with state-specific standard deductions and bracket schedules. SALT interactions are modeled at the federal level before state tax is applied.

---

## Corporate Tax

`CorporateTaxPolicy` scores a change in the federal corporate rate. The record of the
current version, with what was tried and not used, is
[`planning/lanes/REVIEW_corporate_receipts.md`](../planning/lanes/REVIEW_corporate_receipts.md).

### How a rate change is scored

```
ΔRevenue = ΔRate × receipts × 4.80133 × 0.7390 × (1 − 0.8 × new rate)
```

| Piece | What it is | Where it comes from |
|---|---|---|
| receipts | The corporate taxes CBO projects for each year | CBO's February 2026 projection, in `fiscal_model/data_files/cbo_revenue_detail/`. The older comparison rows and the option checks name the projection their own source used |
| 4.80133 | Dollars of taxable income behind each dollar of receipts, after the credits companies use on average | IRS Statistics of Income for 2022 and the Treasury's receipts for fiscal 2022 |
| 0.7390 | The share of a rate change that is left after companies use more tax credits | Set so that one point matches the average of two 2024 estimates of a 28% rate, Tax Foundation's and the Penn Wharton Budget Model's |
| 0.8 × new rate | Tax lost because companies report less profit in the United States | A review of 27 studies ([Heckemeyer and Overesch, 2017](https://ideas.repec.org/a/wly/canjec/v50y2017i4p965-994.html)) |

Three quarters of a calendar year's tax reaches the Treasury in the same fiscal year (IRC
section 6655), so the first year of a change is smaller.

### How far from the published figures

| Change, calendar 2027–2036 | Calculator | Published | Gap |
|---|--:|--:|--:|
| Rate raised to 28% | −$959.2B | −$1,410.0B (Tax Foundation, Options 3.0, Option 49) | 32.0% under |
| Rate cut to 15% | +$932.4B | +$1,104.6B (Tax Foundation, Options 3.0, Option 48) | 15.6% under |

The 0.7390 was set partly from Tax Foundation's 2024 estimate, so these two are not
independent of its model. Its estimate of a 28% rate went from $935.8B in June 2024 to
$1,410.0B in July 2026, while CBO's receipts for 2027–2034, the years both cover, fell by
6.3%. Its pages do not say why.

JCT's estimates are closer. For one more point of rate, the four that CBO published
between 2018 and 2024 are 8.7% from the calculator on average. For two points,
[CBO's Option 51](https://www.cbo.gov/budget-options/62998) of December 2026 raises
$309.8B over FY2027–2036 and the calculator gives $279.9B, 9.7% less.

### What is left out

- The corporate minimum tax (CAMT). Fewer companies would owe it at a higher rate, which
  would lower the revenue.
- Businesses that would change to or from the corporate form.
- The rules for foreign income. Build works out the two foreign-income proposals again
  beside a corporate rate change.
- Differences between companies. Losses and credits enter as averages.

### The older method

`CORPORATE_APP_MODE` has been `derived`, the method above, since 2026-09-11. The older one,
`reported`, prices a rate change on a fixed $1,900B of profits that was fitted to the
Treasury's March 2024 figure. It reads no forecast, so it gives the same answer for any ten
years.

The change was made on a rule fixed in advance. Both of these had to favor `derived`, and
both still do. The figures use the February 2024 projection, except that the proposal in
Treasury's book of May 2021 uses the projection of February 2021:

| | `reported` | `derived` |
|---|---:|---:|
| Average gap over the three published estimates the scorecard then had | 48.2% | **30.3%** |
| Raising the rate to 28%, against four published estimates from −$1,349.9B to −$935.8B | −$1,397.2B, outside | **−$955.3B, inside** |

On the day of the change the first line read 62.8% against 61.4%. The `derived` average
fell when the share left after tax credits was added, and both fell when the 15% proposal
stopped including a tax break for investment. The `derived` one rose from 26.1% on
2026-12-28, when the comparison with the book of May 2021 moved to that book's own ten
years. Neither figure is small.

On the two rows above `reported` is closer, at 4.7% against 23.8%. On CBO's two-point
option it is further away, 28.9% over against 9.7% under. Over all five published
estimates in the scorecard the averages are 30.8% and 27.7%.

**CBO's published loss-firm haircut is transcribed and deliberately not applied.**
`dmyrevnfc = 0.85` and `dmyrevx = 0.80`
(`US-CBO/business-investment-model` @ `6cb4cea6`,
`source_code/Create_Tax_Data.prg:32-33`, derivation at `:21-27`) adjust a
**statutory rate** inside a user-cost-of-capital expression. This module
multiplies a **base** that is CBO receipts ÷ the statutory rate, and receipts are
what loss-making firms' zero tax already produces. CBO itself *divides the factor
back out* at `:172-175` where the other input carries it, **"to avoid
double-counting"**; the module's own SOI file measures those losses at
**8.69–11.58%** of the pre-NOL base (10.25% mean) against CBO's 12.81%. Note the
two constants are **nested, not a financial / non-financial pair**: 0.85 is
loss-making firms alone and 0.80 is that factor times the nonprofit share of
nonresidential investment. `fiscal_model/data_files/corporate/cbo_loss_firm_haircut.csv`
carries them with a computed applicability test so the refusal is checkable.

**Two channels are bounded and unpriced.** The §38(c) general-business-credit
carryforward stock is **$124.47B** (IRS Publication 5108, TY2022) against $72.17B
of claims, under a statutory cap of 75% of regular tax that *rises with the rate*
— the one channel CBO has put a mechanism in writing for (2018 Option 24) and the
one pointing the score *down*. The §904 foreign-tax-credit carryover is a labelled
**$78.02B residual**. Neither can be priced: SOI's excess-credit /
excess-limitation tables exist for **TY2010 only**. CAMT is blocked on a TY2023
Complete Report that does not exist yet.

### Writing Off New Equipment at Once

A business may deduct the whole price of new equipment, software and some structures in the
year it starts to use them. The July 2025 law (P.L. 119-21) made this "bonus depreciation"
permanent for what is bought after January 19, 2025. `fiscal_model/bonus_depreciation.py`
scores a change in the share that is deducted at once
([lane record](../planning/lanes/REVIEW_congress_bonus_depreciation.md)). Its page ends the
write-off for what is put into use after December 31, 2026, the date in the 2017 law's own
schedule. No bill with these terms was found. What cannot be deducted at once is deducted over
the years that the tax law sets, so most of such a score is a change in when tax is paid.

- **What businesses buy.** The purchases of 41 types of assets in each year since 1990, which the
  Bureau of Economic Analysis counts and CBO publishes with its model of business investment.
  After the last year that a projection knew, every type grows with CBO's projection of business
  investment. What falls under the write-off for small businesses (section 179) is left out,
  because it keeps its deduction.
- **The tax rules.** The life of each type, its ordinary schedule and the part of it that
  qualifies come from CBO's CapTax model. Its life under the slow "alternative" system comes from
  the IRS's classes of property.
- **How much is claimed.** Businesses claim the write-off on 61.8% of what qualifies. That is
  CBO's figure, from the Treasury's study of tax returns
  ([Kitchen and Knittel, 2016](https://home.treasury.gov/system/files/131/wp-110.pdf)). It gives
  $523B of write-offs for 2017, where the Joint Committee on Taxation's staff counted $531.9B
  ([JCX-15-21](https://www.jct.gov/publications/2021/jcx-15-21/)).
- **What a deduction is worth.** The Joint Committee lists how much less tax corporations and
  other owners pay because equipment is deducted faster than under the alternative system. Three
  of its lists are used, and one of them is on the law before 2025
  ([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/),
  [JCX-45-25](https://www.jct.gov/publications/2025/jcx-45-25/) and
  [JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/)). Two values for each group are
  fitted to the fifteen yearly amounts by least squares. A dollar written off at once saves a
  corporation 13.9 cents of tax and another owner 18.9 cents. A dollar of ordinary faster
  depreciation saves 20.8 and 23.1 cents, and it is in no score.
- **Losses.** A company with a loss saves nothing until it has a profit. So 16.1% of a change
  counts only in the later years in which such losses are used. That is the size of corporate
  losses beside corporate profits in the IRS's data for 2021.
- **Timing.** Three quarters of a tax year's change arrive in the fiscal year with the same
  number, as for the corporate rate.
- **The response.** None is added. Total investment stays as CBO projects it, which is the Joint
  Committee's rule for a conventional estimate. The
  [view with economic feedback](#capital) counts that businesses would buy less equipment.

**The score.** An end to the write-off raises $538.4B over FY2026–2035. It raises $113.7B in 2027
and $28.1B in 2035, because more and more of the slower deductions come in. A write-off of 50%
would raise half as much. With economic feedback it raises $681.5B: lower interest rates save $66.3B
on the debt that is there anyway, the smaller debt saves $135.6B of interest, and lower output costs
$58.8B of revenue, $55.4B of it because of the smaller stock of equipment.

**The check.** No published score of an end to the write-off was found. So the comparison
`pl119_21_full_expensing` runs the same calculation on the write-off in the 2025 law, which the
Joint Committee scored at $362.7B over FY2025–2034
([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)). On CBO's projection of January
2025 the calculator gives $487.3B, which is 34.4% more. The
[Budget Lab at Yale](https://budgetlab.yale.edu/sites/default/files/page_to_pdf/337/publication_337.pdf)
had $456B for a similar change. The value of a deduction comes from the Joint Committee's lists,
and from the old law to the new one those rise by $292.4B over 2026 to 2028. Its estimate of the
write-off for the same three years is $187.8B, and no document was found that says why. One factor on
every score would close the gap. It would also set an amount to reach a score, so none is applied.

**What is left out.** Improvements inside commercial buildings, which have the same write-off.
Purchases that businesses would move into 2026 to come before the end. State income taxes that
follow the federal rule. And no "Who pays" table is shown, because no published split was found
that covers corporations and other businesses together.

### A Higher Tax on Stock Buybacks

Since 2023 a company listed on a stock exchange pays 1% of what it spends on buying back its
own shares, less the shares that it issues in the same year. `fiscal_model/buyback_tax.py`
scores another rate ([lane record](../planning/lanes/REVIEW_congress_buyback_tax.md)). Its page
sets the rate at 4% from January 1, 2027. S. 4796, the Stock Buyback Accountability Act, has the
same rate from the day it becomes law.

- **What is taxed.** CBO projects what the 1% brings in. Divided by 1%, that is the amount of
  buybacks that the tax reaches: $876B in 2027 and $1,045B in 2034.
- **Timing.** A company pays with its return for the first full quarter after its tax year ends
  ([regulation of July 3, 2024](https://www.govinfo.gov/content/pkg/FR-2024-07-03/html/2024-14426.htm)).
  So the tax on a calendar year arrives in the next fiscal year. Every company is counted as if
  its tax year were the calendar year.
- **Fewer buybacks.** One study with monthly data finds that companies bought back 5% to 10%
  less once the 1% was in force
  ([Bargeron and others, 2024](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4981522)). The
  calculator takes 7.5% for each point, so companies buy back 20.9% less at 4% than at 1%. Two
  things here are assumptions: that every point works like the first, and that the effect lasts.
- **More dividends.** Dividends rise by 1.5% for each point, which is the Tax Policy Center's
  estimate for the 1%
  ([Matheson and Brosy, 2021](https://www.taxpolicycenter.org/taxvox/1-buyback-tax-could-lead-higher-dividend-payouts)).
  Companies pay 77 cents of dividends for each dollar of buybacks that the tax reaches, and a
  dollar of dividends brings 7.2 cents more income tax than a dollar of buybacks
  ([Brosy and Rosenthal, 2024](https://www.taxpolicycenter.org/sites/default/files/publication/165800/what_is_the_us_tax_advantage_of_stock_buybacks_over_dividends.pdf)).
  The rest of the money stays in the companies, and no tax on it is counted.
- **Other taxes.** CBO and the Joint Committee on Taxation count a change in an excise tax after
  what it takes from income and payroll taxes. The yearly percentages are the ones under the
  tariff pages, 24.7% in 2028 and 24.1% in 2035. The case for this step is weaker here than for a
  tax on goods, because companies cannot deduct the tax and pay it out of profits that have been
  taxed already.
- **What is left out.** The bill also stops companies from subtracting the shares that they give
  to top executives and to others who are paid over $1 million a year. No figure for those shares
  was found. Buybacks that companies would move ahead of the start are left out as well.

**The score.** A rate of 4% raises $144.7B over FY2026–2035. The added three points on the
buybacks that CBO projects come to $225.0B. Fewer buybacks take off $62.6B, and lower income and
payroll taxes $39.5B. The tax on added dividends brings $21.7B. The first full year is 2028, with
$16.5B. A response of 5% a point would give $159.6B and one of 10% a point $130.5B. Without the
step for other taxes the score would be $184.2B. With economic feedback it raises $182.9B: lower
interest rates save $12.9B on the debt that is there anyway, and the smaller debt saves $25.3B of
interest. Output hardly changes.

**The check.** The comparison `jct2024_buyback_tax_4pct` runs the proposal in the President's
budget for fiscal year 2025, 4% on buybacks after December 31, 2023, over FY2025–2034. The
calculator gives $170.3B. The Joint Committee had $79B, which the
[Committee for a Responsible Federal Budget](https://www.crfb.org/sites/default/files/media/documents/CRFB_US%20Budget%20Watch%202024_The%20Fiscal%20Impact%20of%20the%20Harris%20and%20Trump%20Campaign%20Plans_Final_10062024.pdf)
prints on page 32. No table of the Joint Committee's own was found. So the calculator is 115.6%
above it. That budget also taxed more of the buybacks of foreign companies, which the calculator
does not price.

Other published figures for the same proposal and years are $166.0B from the
[Treasury](https://home.treasury.gov/system/files/131/General-Explanations-FY2025-Table.pdf),
$129B from [Penn Wharton](https://budgetmodel.wharton.upenn.edu/p/2024-05-22-president-bidens-fy2025-budget-proposal/)
and $78.9B from [Tax Foundation](https://taxfoundation.org/research/all/federal/biden-budget-2025-tax-proposals/).
In January 2025 Penn Wharton had
[$246.4B](https://budgetmodel.wharton.upenn.edu/estimates/2025-01-13-raise-the-excise-tax-rate-on-stock-repurchases/doc.pdf)
for FY2026–2035. That is close to three times CBO's receipts, which is what this method gives with
no response and no step for other taxes. None of these documents says how far companies would cut
their buybacks. For this method to give the Joint Committee's figure, they would have to buy back
54% less at 4% than they do now, where the calculator has 20.9%. The other way to such a figure is
fewer buybacks to begin with.

---

## International Tax

`fiscal_model/foreign_income.py` scores the two live proposals about what American
companies earn from the rest of the world. Both start from today's law, which P.L.
119-21 rewrote from 2026. The record, with the versions that were tried and not used, is
[`planning/lanes/REVIEW_foreign_income.md`](../planning/lanes/REVIEW_foreign_income.md).

### Today's rules

| | through 2025 | since 2026 |
|---|--:|--:|
| Rate on the profits of foreign subsidiaries, before credits (GILTI) | 10.5% | 12.6% |
| Share of the foreign tax on them that can be credited | 80% | 90% |
| Return on tangible assets left out | 10% | none |
| Rate on export income that qualifies for the deduction (FDII) | 13.125% | 14% |

The 12.6% is the 21% corporate rate after a 40% deduction, and the 14% is the same rate
after a 33.34% deduction (IRC section 250).

### The starting point: what the two deductions cost

[JCT](https://www.jct.gov/publications/2026/jcx-56-26/) (JCX-56-26, December 2026)
prices both on CBO's February 2026 baseline, with behavior held fixed:

| $ billions, fiscal years | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|--:|--:|--:|--:|--:|
| Deduction for the profits of foreign subsidiaries | 33.5 | 32.5 | 33.1 | 33.6 | 34.1 |
| Deduction for export income | 23.3 | 24.2 | 24.5 | 24.9 | 25.2 |

After 2030 both grow with CBO's corporate income tax receipts.
[Treasury](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2028.pdf) puts
them at $355.1B and $372.3B over FY2027–2036, against $361.6B and $267.5B here. The two
agree about the first and are 39% apart on the second.

### Foreign profits at the full corporate rate

The proposal ends the 40% deduction and credits all foreign tax instead of 90%, which is
[CBO's Option 52](https://www.cbo.gov/budget-options/62999). With foreign profits `Y`,
foreign tax `T`, a rate `r` and a credited share `c`:

```
due(r, c) = max(0, r × Y − c × T)
effect    = cost × [due(21%, 100%) − due(12.6%, 90%)] / [due(21%, 90%) − due(12.6%, 90%)]
```

`Y` and `T` come from the IRS's country-by-country reports for 2023 ($1,275.4B and
$166.1B), and only their ratio matters. The multiple is **0.845**. Worked out for each
country and added up, as the Biden budgets and H.R. 995 would do it, it is **1.222**, and
the change raises $422.4B over FY2026–2035 instead of $292.0B.

No behavioral response is taken off. At the full rate, profit earned abroad and profit
earned at home pay about the same tax, so moving it saves little.

### Ending the export deduction

The effect is the deduction's cost less **16.8%**: companies report 0.8% less profit here
for each point of tax, and the rate becomes 21%. The 0.8 is the average of 27 studies
([Heckemeyer and Overesch, 2017](https://ideas.repec.org/a/wly/canjec/v50y2017i4p965-994.html)).
The corporate module uses it in the same way.

### How far from the published figures

| Proposal | Calculator | Published | Gap |
|---|--:|--:|--:|
| Foreign profits at the full rate, FY2027–2036 | −$298.7B | −$467.6B (CBO Option 52, estimated by JCT) | 36.1% under |
| End the export deduction, calendar 2027–2036 | −$222.6B | −$166.6B (Tax Foundation, Options 3.0, Option 64) | 33.6% over |

No constant is fitted to either figure. From its second year, JCT's estimate of the CBO
option is about 1.4 times JCT's own estimate of what the deduction costs, although the
option also gives credits back. CBO's page does not say why.

### What is left out

- The corporate minimum tax (CAMT), the BEAT and the exception for highly taxed foreign
  income.
- Differences between companies. One worldwide pool lets every company share every credit.
- The overlap between the two proposals. Ending one deduction makes the other worth more.
  Beside a corporate rate change, Build works each of them out again at the new rate.

### The older module

`fiscal_model/international.py` holds the rules before July 2025: a 10.5% GILTI rate, an
80% credit, a 13.125% FDII rate and a Pillar Two top-up. The pages for adopting Pillar Two
and for the Biden international package still show its scores. Both are archived, because
the calculator does not score them on today's law. Four scorecard rows use the module too,
and they miss figures published on the older law by 23.5% to 44.1%. Two of the four, the
GILTI reform and the package that contains it, rest on an amount set by hand near an older
$280B, so they report as tuned.

---

## Estate Tax

The `EstateTaxPolicy` module (`fiscal_model/estate.py`) scores changes to the exemption and the rate. Each policy names a `mode`.

### The proposals on today's law (`receipts` mode)

CBO projects what the estate and gift taxes collect on the law in force, and the score starts there (`fiscal_model/estate_receipts.py`). Let `R` be CBO's receipts in a fiscal year, `E0` the exemption in force, `X(E)` the total by which estates exceed an exemption `E`, and `f` = 0.9267 the share of the top-rate tax the IRS collected in the anchor year. The amount taxed above `E` is

```
R / (0.40 f) × X(E) / X(E0)        when E is at or above E0
R / (0.40 f) + X(E) − X(E0)        when E is below E0
```

A proposal collects `f` times its rate times that amount, summed over its rate steps. Receipts arrive one fiscal year after the death. Ending the tax collects nothing, so it loses exactly `R`.

- **Receipts**: CBO's revenue projections by category, February 2026 edition, \$35.2B in FY2027 and \$47.2B in FY2035 (`fiscal_model/data_files/cbo_revenue_detail/`). They include the gift tax.
- **Estates between the two exemptions**: the Tax Policy Center's [counts of taxable estates](https://taxpolicycenter.org/taxvox/who-would-be-affected-decrease-estate-tax-exemption) for 2026, 3,900 at \$15M, 12,300 at \$5.17M and almost 100,000 at \$1.19M. Straight lines in logs join the points, and the distribution grows 3.82% a year.
- **The exemption in force**: \$15M for deaths in 2026, \$15.48M in 2027, then CBO's chained CPI. The proposal's \$3.5M is not indexed.
- **Response**: a higher rate shrinks reported estates (elasticity 0.16), and 10% moves into lifetime gifts, a share with no source. Together they take 11.4% off the \$3.5M proposal. Ending the tax has no response.
- **Left out**: portability between spouses, state death taxes, trusts and valuation rules.

On FY2026–2035, a \$3.5M exemption with a 45% rate scores **−\$431.7B** and ending the tax **+\$352.0B**. The first may be too small. On the counts alone, the July 2025 law's higher exemption costs less than CBO and JCT say it does, so there is probably more wealth between \$7M and \$15M than the counts show.

| Check | Calculator | Published | Gap |
|---|--:|--:|--:|
| The 2021 "For the 99.5 Percent Act", on the law of that time | −\$331.0B, FY2022–2031 | −\$429.6B ([JCT](https://www.sanders.senate.gov/wp-content/uploads/For-the-99.5-Act-JCT-Score.pdf), FY2021–2031) | 22.9% under |
| Ending the estate and gift tax | +\$402.7B, FY2027–2036 | +\$407.2B ([Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-estate-and-gift-tax/), 2027–2036) | 1.1% under |

JCT's total also covers limits on valuation discounts and tighter rules for trusts and gifts, which the calculator does not score. The second row compares CBO's projection with Tax Foundation's and says little about the calculator.

### The older modes

`reported` repeats a fitted annual and is the default for a policy built without a mode. The extension of the 2017 exemption uses it. `derived` prices an exemption from a size distribution fitted to IRS *Estate Tax Statistics*, on the law before July 2025, and is what leave-one-out runs for that extension.

---

## Payroll Tax and Social Security

The `PayrollTaxPolicy` module (`fiscal_model/payroll.py`) scores changes to the Social Security taxable maximum, payroll taxes above an earnings threshold, new flat payroll taxes, and the Net Investment Income Tax (NIIT).

### Changes to the taxable maximum, and a tax above a threshold

The 12.4% Social Security tax applies to pay up to a yearly maximum ($184,500 in 2026). Three proposals reach pay above it, and all three are priced the same way (`PayrollTaxPolicy.newly_taxed_pay`):

| Proposal | Pay that becomes taxable in year *y* |
|---|---|
| Remove the maximum | all pay above *cap(y)* |
| Raise the maximum to cover 90% of earnings | pay between *cap(y)* and 1.80961 × *cap(y)* |
| Tax earnings above \$250,000 (the "donut hole") | pay above the higher of \$250,000 and *cap(y)* |

```
covered(y)            = CBO's wages(y) × 11,755.9 / CBO's wages(2023)
pay_above(cap(y), y)  = (1 − share_below(y)) × covered(y)
pay_above(level, y)   = pay_above(cap(y), y) × W_2025(level / a(y)) / W_2025(cap(y) / a(y))
tax(y)                = 12.4% × newly_taxed_pay(y) × (1 − lost(y))
score(fiscal year y)  = share(y) × tax(y) + (1 − share(y − 1)) × tax(y − 1)
```

- **The pay above the maximum.** `share_below(y)` is the part of covered earnings that is below the maximum. CBO prints it for every year in its long-term economic projections ([publication 57054](https://www.cbo.gov/publication/57054), series `earnings_below_taxable_max_share` in [CBO's data repository](https://github.com/US-CBO/cbo-data)). In the projection of February 2026 it falls from 83.3% in 2026 to 82.2% in 2036, because CBO expects high pay to grow faster than the rest. The self-employed are in it.
- **Covered earnings.** These are CBO's wages and salaries for the calendar year, times one ratio measured on 2023: the \$11,755.9 billion of earnings that Social Security covered (table 4.B1 of its [statistical supplement for 2025](https://www.ssa.gov/policy/docs/statcomps/supplement/2025/4b.html)) over CBO's wages of that year. The ratio is 1.002, and it was between 0.989 and 1.006 in every year from 2010 to 2024.
- **The spread.** `W_2025` is the Social Security Administration's 2025 table of workers by net compensation (netcomp.cgi, the latest year published). It only says how the pay above the maximum is spread over higher levels. The levels move with `a(y)`, the growth of average wages since 2025. The table has no self-employment, and that self-employed people's pay is spread like wages is an **assumption**.
- **The maximum.** `cap(y)` is CBO's projected maximum (publication 53724). Its growth also gives `a(y)`.
- **The 90% level.** CBO's option states it: \$305,100 in 2024, by the Joint Committee on Taxation's estimate, against a maximum of \$168,600, and indexed as the maximum is. That fixes the ratio of 1.80961.
- **The threshold is not indexed.** The donut closes once the maximum passes \$250,000, in 2035 on CBO's February 2026 path.
- **The offset.** `lost(y)` is what income and payroll taxes lose for each dollar of the new tax ([next section](#what-a-payroll-tax-costs-in-other-taxes)). CBO applies an offset too and does not print its size.
- **When it arrives.** Pay is taken to be even over the year. Employers send the tax in within days of payday ([IRS](https://www.irs.gov/node/68486)). By the end of September three quarters of the year's pay has been paid, so a worker has passed the maximum only if the whole year's pay is more than four thirds of it. That makes `share(y)` 57.6% for the tax above the maximum, 56.1% between the maximum and the 90% level, and 58.2% above \$250,000 in 2026. The rest arrives in the next fiscal year ([all shares](#when-the-money-arrives)). Before seasonal adjustment, 73.8% to 74.0% of a year's wages were paid by September in 2022 to 2024 ([BEA](https://fred.stlouisfed.org/series/NA000275Q)). If the missing point all belonged to workers above the maximum, 52% to 53% would arrive instead of 57.6%, and removing the maximum would raise less than 1% less.
- **Benefits.** None of the three counts the higher benefits that would go with higher taxed earnings. CBO's figures for the donut and for elimination have none to count. Its figure for the 90% maximum does net them out.

**Two checks on the amount.** Neither is a score, and neither sets an input. The tax on the pay below the maximum, counted when it is paid, comes to about 1% more than the receipts CBO projects, in every year from 2026 to 2036 and with the government's own share for its workers added back. And the Joint Committee's level for 2024, \$305,100, covers 90.1% to 90.4% of earnings here, depending on the projection.

Nothing here is fitted to a target. Against CBO, each on CBO's own window:

| Proposal | Calculator | CBO | Gap |
|---|--:|--:|--:|
| Remove the maximum, FY2027–2036 | −\$2,091.0B | −\$1,893.3B ([Option 49](https://www.cbo.gov/budget-options/62996), December 2026) | 10.4% over |
| 90% maximum, FY2025–2034 | −\$955.3B | −\$727.6B ([Option 62](https://www.cbo.gov/budget-options/60955), December 2024) | 31.3% over |
| Tax above \$250,000, FY2025–2034 | −\$1,562.9B | −\$1,426.8B (Option 62) | 9.5% over |

On the app's window, FY2026–2035, they score −\$2,003.8B, −\$1,022.5B and −\$1,745.1B.

**CBO's first years are half as large.** For removing the maximum CBO has \$54.4B in the first year and the calculator \$104.0B, for the tax above \$250,000 \$35.7B and \$68.0B, and for the 90% maximum \$22.5B and \$47.4B. CBO gives no reason. Its tax of 1% on all wages, which has no maximum, starts more slowly than the calculator's too. A delay of a quarter would fit that tax, and it would bring the other three first years to \$48.6B, \$32.3B and \$20.5B, 9% to 11% below CBO's. No document was found that describes one, and CBO's estimates for one more point of the payroll taxes that exist already come close to nine months, so the calculator has none.

**After the first year the difference grows.** In the second year the calculator is 1% above CBO for removing the maximum, 1% below for the tax above \$250,000 and 18% above for the 90% maximum. In the tenth it is 14%, 14% and 41% above. CBO seems to take a growing part off the new tax. Set against the pay that the calculator takes from CBO's projection, this much of the new tax is left in CBO's amounts and in the calculator's:

| Proposal | CBO, second year | CBO, tenth year | Calculator, second year | Calculator, tenth year |
|---|--:|--:|--:|--:|
| Remove the maximum | 59.5% | 52.4% | 60.3% | 59.8% |
| Tax above \$250,000 | 58.6% | 50.6% | 57.9% | 57.7% |
| 90% maximum | 62.6% | 51.1% | 73.6% | 72.1% |

CBO does not print these parts, and its pages do not say why they would fall. For the 90% maximum CBO also takes later benefits off, which were 2.5% of its estimate in 2018. Setting the calculator's offset to match would be tuning, so it stays as it is.

Until December 28, 2026 Social Security's table alone set the pay above the maximum. The self-employed were missing, and the spread of pay stayed as it was in 2025, so there was 11% less pay to tax in 2026 and 16% less in 2036. The three comparisons were closer then, at 6.1% under, 5.9% under and 13.0% over, because too little pay to tax made up for part of what CBO takes off. The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_pay_above_maximum.md`.

The rule for the first year had changed earlier that day. Until then the first fiscal year took nine months of the tax, and each later one took the calendar year of its own number whole. That made the three scores 3% to 4% larger. The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_payroll_arrival.md`.

**What these replaced.** Until 2026-11-19 (the donut) and 2026-12-23 (the other two), each score was a typed annual equal to its target divided by ten: \$270B, \$320B and \$80B a year. They reproduced the targets exactly, and two of the targets were credited to the Social Security Trustees, who publish no ten-year dollar figure for either design. The actuaries score them in percent of taxable payroll. The search is in [`docs/VALIDATION.md`](VALIDATION.md#the-two-ocact-payroll-targets-said-out-loud), and the lanes are `planning/lanes/B3_ss_donut_mechanism.md` and `planning/lanes/REVIEW_social_security_cap.md`.

### What a payroll tax costs in other taxes

A payroll tax lowers other taxes in two ways, and both come off the score (`fiscal_model/payroll_offset.py`). They start from CBO's convention that total compensation does not change.

1. **Lower pay.** What employers pay in new tax comes out of pay, and less income and payroll tax is owed on it.
2. **Untaxed pay.** Some pay moves into benefits that are not taxed, because the new tax makes a dollar of wages worth less to the worker.

For each dollar of new tax, other taxes lose

```
lost = s × f × (m + n × t)
     + n × E × [(1 − s) / (1 − m + e) + s / (1 + e)] × (m + t)
```

| Letter | Meaning | Value |
|---|---|---|
| `s` | The employers' share of the new tax | half for Social Security's tax and for CBO's options of 2018 and 2020 on the Medicare tax. None where employees owe the tax alone, as in CBO's options of 2022 and 2024 |
| `f` | How much of each dollar that employers pay comes out of taxed wages | 82% below the maximum, from CBO's two rates for 2018 (27.1% on all labor income, 32.9% on wages). All of it above the maximum, an **assumption** |
| `m` | Income tax and both halves of the payroll tax on the last dollar of wages. `e` is the employers' half in it | by year and by who pays, in the next table |
| `t` | The rate of the new tax | the proposal's |
| `n` | 1 if the new tax reaches the last dollar of a person's wages, 0 if it does not | 0 for people above a higher maximum, and for people above today's maximum when the rate rises |
| `E` | How strongly pay moves into untaxed forms | 0.25, an **assumption** |

Both lines are averages over the people who pay, weighted by what they pay.

| Who pays | Income tax on the last dollar | Payroll tax on it, both halves |
|---|---|---|
| Everybody, for a tax on all wages | CBO's rate on labor income for the year, times 21.9 / 18.5. That is 21.8% in 2026 | CBO's rate for the year, times 11.0 / 8.7. That is 11.1% in 2026 |
| People below the Social Security maximum | worked out here, 20% on average in 2026 | 15.3%, or 2.9% in jobs outside Social Security |
| People above it | worked out here, 34% on average in 2026 | 2.9%, and 3.8% above \$200,000 (\$250,000 for a couple) |

- **The two ratios** are the rates on wages over the rates on all labor income, benefits included, in CBO's report [*Marginal Federal Tax Rates on Labor Income*](https://www.cbo.gov/publication/54911) of January 2019, Table B-1. CBO prints the yearly rates with each projection.
- **The income tax worked out here** is what the returns behind the SALT and minimum-tax calculations save when they have 1% less wages, in each year and on the law of the projection. Each person's own wages come from the [household file](#the-household-file), because the maximum is each person's, and Social Security's table of wages gives the weights. It leaves out credits and the income limit on the SALT cap.
- **A check.** For the wages of everybody, the same calculation comes within about 0.6 points of CBO's income tax rate on wages in every year, on today's law and on the law before July 2025.

What this takes off, over FY2026–2035:

| Proposal | Share of the new tax |
|---|--:|
| Tax above \$250,000 | 40.5% |
| Remove the maximum | 40.0% |
| 90% maximum | 25.7% |
| Rate to 13.4% | 18.6% |
| New state and local workers | 18.5% |
| A 1% tax on all wages that employees owe | 12.1% |

The 90% maximum loses less than the other two because fewer people respond. Without a maximum, and with the tax above \$250,000, everybody who pays owes the new tax on another dollar too. People above the 90% level do not. They owe 55% of that proposal's tax, a fixed amount each, and a dollar moved into benefits saves them none of it.

The rate to 13.4% and the new state and local workers follow the Social Security actuaries' yearly amounts, which already count the Social Security tax that is lost on lower pay. Only income tax and Medicare tax come off those. The actuaries count calendar years. Of the higher rate's tax 78.5% arrives in the same fiscal year, and of the new workers' 75%, because few of them earn more than the maximum.

Until December 28, 2026 one rate, 31%, stood for everybody and every year, and people responded to a tax that their next dollar does not owe. That took 31.2% off every change to the maximum. The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_payroll_offset.md`.

### The investment tax on active owners' profits

High earners pay 3.8% either as the net investment income tax (NIIT) or, on wages, as
Medicare tax. The profits that owners take from an S corporation or limited partnership
they work in can escape both. The site's proposal charges the 3.8% tax on those profits
from January 2027.

The calculator cannot tell which owners work in their business. It has the IRS's count of S
corporation profits by class of income for 2023, which the
["Who pays" table](#pay-by-income-class) goes by, and that count has every owner in it and no
limited partner. So the page repeats
[CBO's yearly estimate](https://www.cbo.gov/budget-options/63003) (Option 56, December
2026), kept in `data_files/payroll/cbo_62259_option56.csv`. No behavioral offset is taken
off, because the Joint Committee on Taxation made the estimate and its estimates already
allow for one. The total is −$342.2B over FY2027–2036. The page's years are FY2026–2035,
which hold nine years of the tax, and the score is **−$300.3B**. A row that repeats a published score is not a test, so `expand_niit` stays
with the tuned rows. Published estimates differ:
[Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/expand-the-net-investment-income-tax-base-to-include-active/)
has −$469.6B over 2027–2036.

Until December 2026 the page repeated $25.0B in every year, from JCT's November 2021
estimate for the Build Back Better Act.

---

## Alternative Minimum Tax

The `AMTPolicy` module (`fiscal_model/amt.py`) scores the individual AMT and the Corporate Alternative Minimum Tax (CAMT).

### Individual AMT

The individual AMT is a second tax calculation on a broader measure of income (AMTI), with two
rates, 26% and 28%, above a large exemption ($88,100 single in 2025). A taxpayer pays the
higher of regular tax and the minimum tax:

```
minimum_tax = 26% × (AMTI − exemption), and 28% on the part above $239,100 (2025)
tax_owed    = max(regular_tax, minimum_tax)
```

The household calculator above does this return by return, for the "Who pays" tables. `AMTPolicy`
does not. It starts from published totals, in one of three modes.

The 2017 law cut AMT exposure sharply by raising the exemption and the income at which it phases out, and the July 2025 law made most of that permanent.

**Repealing the tax on today's law (`current_law` mode).** The site's repeal
proposal costs what CBO's February 2026 projection says the individual AMT will
raise: \$7.0B in 2026 and \$8.2B in 2035, with no behavioral response. Most of a year's
AMT is settled with the return of the next spring ([when the money
arrives](#when-the-money-arrives)), so fiscal 2026 loses a tenth of the first year, and
the score is **+\$67.4B** over the window. Tax Foundation puts a repeal over 2027–2036 at
[+\$271.1B](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-individual-alternative-minimum-tax/),
where CBO expects the tax to raise \$74.6B. Its page does not explain the
difference, and no third projection on today's law was found.

**The two older modes** measure from the law before July 2025, under which the
exemption would have fallen in 2026. `AMTPolicy.mode` selects between `reported` — the fitted annual,
which reproduces the carried benchmark by construction — and `derived`, a
year-indexed affected-payer and average-liability path read from **TPC Table
T25-0049** ("Aggregate Alternative Minimum Tax Projections, 2024–2035", April
2025), transcribed to `fiscal_model/data_files/amt/tpc_t25_0049_aggregate_amt.csv`
with the table's own footnotes. The baseline leg is evaluated at the current-law
exemption and the policy leg at the reform exemption; revenue and payers are each
interpolated between the two regime anchors and the average liability is their
ratio (interpolating the average separately is unsafe — the two are individually
monotone in the exemption but their product turns upward, so an exemption
*increase* prices as a revenue gain).

The TPC table's baseline is the law in place as of 1 January 2025, so it carries
the TCJA sunset: AMT payers go from **0.2M in 2025 to 7.6M in 2026** — a cliff,
not a ramp — and the post-sunset path then grows from **$71.6B in 2026 to
$124.2B in 2035**. The derived ten-year cost of extending TCJA AMT relief is
therefore **$776.2B**, above the flat identity's ~$73B/yr, and full repeal from
2026 is **$862.0B**. Both were a tenth higher until the money counted in the fiscal
year it arrives in.

**`reported` is the default for a policy built without a mode, and stayed there
when the targets were corrected.** Owner Decision 1's rule is that a module keeps its fitted mode
until its derived error beats its fitted error, and across the three AMT
benchmarks it does not: **22.3% reported against 49.6% derived**. The table has both on the
pages' ten years.

| Benchmark | Target | Reported (fitted) | Err | Derived (structural) | Err |
|---|--:|--:|--:|--:|--:|
| `extend_tcja_amt` | $1,357.1B | $450.5B | **−66.8%** | **$776.2B** | **−42.8%** |
| `repeal_individual_amt` | $450.0B | $450.5B | +0.1% | $862.0B | +91.5% |
| `repeal_corporate_amt` | $220.0B | $220.1B | +0.05% | $252.2B | +14.6% |
| **Mean abs** | | | **22.3%** | | **49.6%** |

Read the two rows on which derived loses before treating that mean as evidence
for the fitted path: both are targets a constant was fitted to, so their ~0% is bookkeeping,
and `repeal_corporate_amt`'s derived path is the flat base `loo.py`'s leakage
guard already flags. **The one AMT benchmark whose target no constant was fitted
to is the one derived wins**, by a factor of 1.6. `AMT_SCORECARD_MODE` also stays
`reported`; `derived` is the default in the held-out validation path.

**Extending the 2017 law's relief uses `derived` since 2026-12-24**, on its archived page
and on the scorecard. The fitted annual had been set to reach an older $450B, so the 66.8%
in the table above measured the distance between two outside figures. The page went from
+$450.9B to +$855.3B, and three days later to **+$776.2B** with the money in the fiscal year
it arrives in. The comparison runs on the years of CBO's figure since December 28, 2026,
FY2025–2034, and reads **+$669.1B**, 50.7% under it. CBO scores the higher exemption inside
a full extension of the law, where lower regular rates push more filers into the AMT, and
this calculator scores it alone.

**The phase-out is modeled.** The exemption shrinks by 25 cents for each dollar of income above
a threshold, and by 50 cents from 2026 under the July 2025 law. `AMTPolicy` takes
`phase_out_threshold_change`, `new_phase_out_threshold_mfj` or `new_phase_out_rate`, and reads
the amounts in law for each year from `data_files/amt/statutory_amt_parameters.csv`, which
copies them from the IRS's yearly Revenue Procedures.
`create_amt_phase_out_threshold_change` scores a change in the threshold alone, measured from
the law before July 2025. No proposal on the site makes that change.

### Corporate AMT (CAMT)

The Inflation Reduction Act of 2022 set a 15% minimum tax on the book income of corporations that report more than $1 billion of it.

The site's proposal to repeal it repeats what the Joint Committee on Taxation expected the tax to raise, $222.2B over FY2022–2031 ([JCX-18-22](https://www.jct.gov/getattachment/efcca154-9fc1-4e72-83c0-d78b9e7372eb/x-18-22.pdf)). That is carried as one yearly amount that grows with the economy, and no company accounts are used, so a close match on that row says little. Tax Foundation's July 2026 estimate of repeal is +$360.9B over 2027–2036 ([Option 74](https://taxfoundation.org/tax-reform-guide/option/repeal-the-corporate-alternative-minimum-tax/)).

---

## Tax Credits

The `TaxCreditPolicy` module (`fiscal_model/credits.py`) models the Child Tax Credit (CTC) and Earned Income Tax Credit (EITC), including phase-in, phaseout, refundability, and expansion scenarios.

### Child Tax Credit

```
credit     = max(0, amount_per_child × children − $50 per $1,000 of income above the threshold)
offsets    = min(credit, income tax)
refundable = min(credit − offsets, $1,700 × children, 15% × (earnings − $2,500))
```

**Key parameters (2026)**:
- $2,200 per child, rising with prices after that
- Phaseout: 5 cents per dollar above $200K (single) / $400K (MFJ)
- Refundable up to $1,700 per child, at 15% of earnings above $2,500 (Additional CTC)

### Restoring the 2021 credit, against today's (`current_law` mode)

The 2021 law raised the credit to \$3,000 a child, \$3,600 under six, for one year. The site's proposal restores that for good. `fiscal_model/credits_current_law.py` works out each family's credit under both laws in each year and adds up the differences.

- **Today's credit** comes from CBO's February 2026 tax parameters: \$2,200 a child in 2026 rising to \$2,700 in 2035, the refundable part, the 15% phase-in above \$2,500, and phase-outs from \$200,000 for a single parent and \$400,000 for a couple.
- **The 2021 credit** is fully refundable and covers 17-year-olds, and the extra amount phases out from \$150,000 for a couple, \$112,500 for a head of household and \$75,000 for anybody else. Its amounts are not indexed, as in the 2021 law. Where today's credit is larger, the family keeps today's.
- **The families** are those in the Census Bureau's survey (CPS ASEC 2024), with incomes grown by CBO's wages per return. They are all the families of the [household file](#the-household-file), whether or not they file a return, because this credit reaches people who do not. Families with children are reweighted so that each age band (under 6, 6 to 16, and 17) has as many children as CBO projects for the year. CBO expects 71.5 million children under 18 in 2026 and 65.7 million in 2035. Published estimates put 28% of children in families that earn too little for the full credit, and the file has 29%.
- **Left out**: any change in work, and families who do not claim. In 2026 about 6% of the money goes to families that file no tax return today. The same steps for 2021 itself come to 3% more than the IRS paid ([the household file](#the-household-file)).

It scores **+\$638.9B** over FY2026–2035. The cost of a tax year falls from \$84.2B in 2026 to \$51.2B in 2035, because today's credit rises with prices and the 2021 amounts do not, and because the number of children falls. About half of each year's credit is paid out in the spring after it, which is the next fiscal year. Without 17-year-olds it comes to \$535.8B over the calendar years 2027 to 2036. [Tax Foundation](https://taxfoundation.org/blog/child-tax-credit-expansion-cost/) has \$553.2B for the same design, so the calculator reads **3.1% under**.

An older row, `biden_ctc_2021`, still repeats the \$1,600B estimate from 2021, when the credit was due to fall to \$1,000. No page uses it.

### The American Family Act's monthly credit, against today's

H.R. 2763 and S. 1393 of the 119th Congress would end today's child credit and pay one every month. `fiscal_model/monthly_child_credit.py` holds the terms of the [bill](https://www.govinfo.gov/content/pkg/BILLS-119hr2763ih/html/BILLS-119hr2763ih.htm), and the household calculator (`microsim/engine.py`) works out what each family gets.

- **The amount.** \$300 a month for a child aged 6 to 17, a fifth more for a child under 6, and eight times as much for the month of birth. The \$300 is set for 2025 and rises with the CPI-U, with the increase rounded to \$10. CBO's prices make it \$310 in 2026 and \$380 in 2035. All of it is paid out, whatever the parents earn.
- **Two steps down.** Above \$170,000 for a couple and \$127,500 for a single parent in 2026, a month's credit falls by a twelfth of 5% of the income above the line, until \$166.67 a child is left. Above \$400,000 and \$300,000 it falls at the same rate to nothing. The first pair of lines rises with prices. The second pair and the \$166.67 do not.
- **What it replaces.** Today's child credit ends. The \$500 for every other dependent stays, and 17-year-olds move from that one to the new credit. Nobody keeps today's amount where it is larger, so about 2.3 million families would get less in 2026, by \$282 on average.
- **The families** are the ones that price the 2021 credit, with CBO's number of children. The share of the children under 6 who are born in the year is CBO's too.
- **Left out**: any change in work, families who do not claim, families in Puerto Rico (who would qualify), and the rule that lets a family use its income of one of the two years before. The survey does not say who has a Social Security number. Today's credit needs one and the new one would not, and everybody is taken to have one, which makes the cost too low.

It scores **+\$1,461.9B** over FY2026–2035. The [Tax Policy Center](https://www.urban.org/research/publication/making-life-more-affordable) has \$1,353.5B. The center takes the bill to be in force since January 2025. On those terms the calculator has \$1,462.9B and reads **8.1% over**.

Today's credit does not explain the gap. The household file has \$1,357.7B of it over the ten years, where CBO projects \$1,345.2B, and with CBO's amount the score would be 8.9% over. The file of before December 27, 2026 had \$1,260.6B, and this section named that shortfall as most of the gap. One reason that is left is who claims. The calculator pays the credit to every family that qualifies, and in 2026 about 5% of the money goes to families that file no tax return today. The center's brief does not say how many of them it counts. For the credit of 2021, which also reached nearly every family, the same steps come to 3% more than the IRS paid.

The table of who pays ranks families by adjusted gross income and gives the top fifth 15% of the money. The center ranks people by a wider measure of income that allows for the size of the family, and gives the top fifth 1%. The same families, ranked by income with Social Security over the square root of the family's size and with equal numbers of people in each fifth, give 40%, 24%, 19%, 15% and 2% from the lowest fifth to the highest, beside the center's 33%, 27%, 22%, 16% and 1%.

### The 2021 credit for workers without children, against today's

The 2021 law also raised the earned income credit for workers without children, for one year. The site's proposal brings that credit back for good, with its dollar amounts raised for prices since 2021 (`create_restore_2021_childless_credit`). The same code compares it with today's credit, family by family in each year.

- **Today's credit** comes from CBO's tax parameters. In 2027 it is at most \$681 and covers ages 25 to 64.
- **The restored credit** is at most \$1,883 in 2027, reached at \$12,310 of earnings. It falls once income passes \$14,560 for a single person or \$22,020 for a couple. The rate is 15.3% both ways, twice today's. All three amounts rise with chained CPI after 2027, and ages 19 and over qualify with no upper limit.
- **Students.** The 2021 law left out students under 24 who study at least half time. The survey says who studies full time, and they are left out. Those who study half time are counted.
- **Left out**: any change in work, and people who do not claim. The file has \$1.9B of the credit that these workers got in 2023, and the IRS has \$2.5B, so the cost may be too low.

It scores **+\$122.0B** over FY2026–2035. It costs \$13.0B to \$13.7B a tax year, and nine tenths of a year is paid out in the spring after it, so fiscal 2026 has \$1.3B. Over the calendar years 2027 to 2036 it comes to \$135.1B, and [Tax Foundation](https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/) has \$143.2B for the same design, so the calculator reads **5.6% under**.

An older row, `biden_eitc_childless`, is the same credit from tax year 2024, as in the President's budget for 2025. [Penn Wharton's review](https://budgetmodel.wharton.upenn.edu/issues/2024/5/22/president-bidens-fy2025-budget-proposal) of that budget prints its amounts for 2024: at most \$1,749, reached at \$11,430 of earnings and falling from \$13,510 of income. It costs \$133.4B over FY2025–2034, where the Treasury has \$162.6B, 17.9% under. No page uses it.

### The derived path — per-unit over CPS ASEC tax units (Wave 3, lane L3)

`TaxCreditPolicy` carries a module-local `mode`. In `reported` mode — the
default for a policy built without one — it returns the fitted annual. In `derived` mode it builds
**two** parameter sets, the counterfactual schedule and the reform schedule, runs
`MicroTaxCalculator` over the CPS ASEC tax units under each, and takes the
**weighted difference in final tax liability**. That is the right quantity rather
than a gross credit total: it carries the non-refundable credit's tax limit and
the refundable leg's earnings phase-in, which is precisely what a
`Δcredit × units × participation` identity omits and why the old path understated
every expansion.

**One proposal uses it by default**: the extension of the 2017 child credit, on an archived
page. It runs on the families of the [household file](#the-household-file), with
CBO's income per return in 2025, incomes that grow 3% a year after that, and no change in work.
The number of children is the survey's, the same in every year.
With the money in the fiscal year it arrives in, it scores **+$721.0B**, beside the Tax Policy
Center's +$692.8B, 4.1% over. The page covers FY2026–2035, and the published figure FY2025–2034,
with nothing in the first year and half a year in the second. On those years the calculator has
$644.9B, 6.9% under.

**The counterfactual moves with the law.** IRC §24's $2,000 reverts to $1,000
after 2025 (P.L. 115-97 §11022(b)) under the law before July 2025, so a ten-year
window opening in 2025 is scored against the $2,000 credit for one year and the
pre-TCJA regime for nine. Against a fixed $2,000 baseline the 2021 credit costs
**$885B** over the ten tax years 2025 to 2034; against the counterfactual the statute
specifies, **$1,567B**. Of that $1,484B arrives in the ten fiscal years, 7.3% under the
$1,600B published in 2021. That single point is worth
more than 40 percentage points on the held-out `biden_ctc_2021` case.

**`expand_qualifying_age`, `include_childless_adults` and `take_up_rate_change`
are read now.** They were dataclass fields no code path touched, because the old
identity had nowhere to put an eligibility expansion and the microdata carried
only an under-17 headcount. `make_fully_refundable` and `remove_phase_out`
used to return flat constants, and are now priced family by family too.

**Microdata provenance (owner Decision 4: fetch, never vendor).**
`scripts/fetch_cps_asec.py` downloads the March 2024 CPS ASEC public-use archive
(`asecpub24csv.zip`, 148,664,101 bytes, SHA-256
`cdb39cdac34bef99dd0940ab28e306f692404c2eea44d85dfd634214872a0a09`) into a cache
**outside the repository**, verifies the checksum and extracts `pppub24.csv`, `hhpub24.csv` and
`ffpub24.csv` (people, households and families). `data_builder.py` then writes
`tax_microdata_2024.csv`, one row per possible return. The same three files always give the same
file, byte for byte.

### Earned Income Tax Credit

The credit is worked out family by family, from earnings, income, marital status and the number of children. The household calculator uses the schedule for tax year 2024 (Rev. Proc. 2023-34 §2.06). The proposal scored against today's law reads CBO's amounts for each year instead.

| Children | Phase-in Rate | Max Credit | Phaseout Rate |
|----------|-------------|----------|--------------|
| 0 | 7.65% | $632 | 7.65% |
| 1 | 34.0% | $4,213 | 15.98% |
| 2 | 40.0% | $6,960 | 21.06% |
| 3+ | 45.0% | $7,830 | 21.06% |

`microsim/engine.py` reads this schedule from `credits_core` rather than
duplicating it. Two defects closed with that change: the engine had applied a
single 21.06% phaseout rate to *every* child count, and carried a stale vintage
of the maxima. A third is arithmetically larger — the engine counted the EITC's
**qualifying children** with the CTC's under-17 column, where IRC §32(c)(3)
counts children under 19, or under 24 and a full-time student. On the rebuilt
file that is **79.7M against 65.0M**, a 23% undercount of the population the
credit is scaled on. Fixing it raises baseline EITC and moves no benchmark,
because every EITC-relevant reform is differenced against the same baseline.

---

## Tax Expenditures

The `TaxExpenditurePolicy` module (`fiscal_model/tax_expenditures.py`) scores changes to major itemized deductions and exclusions.

### SALT Cap

The TCJA capped the State and Local Tax (SALT) deduction at $10,000. **That is no
longer current law, and since PR #161 the module says so.** `SaltCapBaseline`
carries three named cap paths, transcribed from IRC §164(b)(6)–(7) as amended by
**P.L. 119-21 sec. 70120**:

| taxable year beginning in | limitation | MFS | phase-out threshold | MFS threshold |
|---|--:|--:|--:|--:|
| 2025 | $40,000 | $20,000 | $500,000 | $250,000 |
| 2026 | $40,400 | $20,200 | $505,000 | $252,500 |
| 2027 | $40,804 | $20,402 | $510,050 | $255,025 |
| 2028 | $41,212.04 | $20,606.02 | $515,150.50 | $257,575.25 |
| 2029 | $41,624.16 | $20,812.08 | $520,302.01 | $260,151.00 |
| 2030 and after | $10,000 | $5,000 | — | — |

2027–2029 are computed from the statute's own **101 percent** rule, and CBO's February
2026 tax parameters print the same $40,804 for 2027. The
phasedown of §164(b)(7)(B)–(C) reduces the cap by **30 percent of the excess** of
modified AGI over the threshold, with a floor at $10,000 ($5,000 MFS), and does
not apply to years beginning after 31 December 2029:

```
cap(y, magi) = max(10_000, L(y) − 0.30 × max(0, magi − T(y)))
```

It completes at MAGI of $600,000.00 (2025) rising to $625,715.87 (2029).

**A score works out who would itemize.** A taxpayer deducts the standard deduction or a list
of itemized deductions, whichever is larger. A higher cap lets people who itemize deduct more,
and it brings in people who take the standard deduction now. `fiscal_model/salt_itemizers.py`
counts both groups:

1. `scripts/fit_salt_itemizers.py` reads IRS SOI Tables 1.2 and 2.1 for 2023. For 15 income
   classes from $15,000 up and four filing statuses, it finds how much state and local taxes
   vary as a share of income, and how much all other deductions vary. Both spreads are
   lognormal, and independent of each other. They are the ones for which the right number of
   returns itemizes the right amounts: exactly from $30,000 to $1.5 million, within 8% below
   that and within 2% above it.
2. Incomes, taxes paid and other deductions grow with CBO's projection of income per return,
   and the number of returns with its projection of returns.
3. In each year every return takes the larger deduction under that year's law. Its income tax
   is worked out with the deduction for state and local taxes and again without it. The tax
   includes the AMT, the lower rates on gains and dividends, and the limit on itemized
   deductions in the top bracket. Each year's amounts come from CBO's table of tax parameters.

The difference between the two taxes, added up over returns, is what the deduction costs in
that year. **A score is the difference between two such costs,** one for each cap. Today's
deduction costs $58.2B in 2026, and $21.4B in 2030, when the cap is $10,000 again. With no cap
it would cost $128.6B and $149.9B.

**No input was set to reach a published score.** The method was checked against counts and
costs that are not scores of a proposal. The calculator's costs in this table are for tax years:

| Check | Calculator | Published |
|---|---:|---:|
| Returns that itemized in 2017, worked out from 2023 | 47.4 million | 47.1 million (IRS) |
| Their state and local taxes | $617B | $624B (IRS) |
| Returns that would itemize in 2026 if the 2017 law had ended | 58.4 million | 57.8 million (CBO, June 2024) |
| Cost of today's deduction, fiscal 2026–2030 | $271B | $281B ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/)) |
| Returns that itemize in 2030 on today's law | 14.8 million | 22.6 million (CBO, February 2026) |
| Cost if the 2017 law had ended, fiscal 2026–2028 | $463B | $550B ([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/)) |
| Cost of today's deduction, fiscal 2031–2035 | $114B | $123B ([Treasury](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2027.xlsx)) |

The last two were opened after the method was fixed, each with a range written down first. The
Joint Committee's figure was inside its range and the Treasury's was not: the calculator was
expected above it and came out below. The checks and the full list of weak spots are in
[`planning/lanes/REVIEW_salt_method.md`](../planning/lanes/REVIEW_salt_method.md).

**Each score runs on its own document's law, incomes and years**
(`scenarios.SALT_SCORING_BASELINES`):

| Score | Years | Rest of the income tax | Calculator | Published |
|---|---|---|---:|---:|
| End the cap (a page) | FY2026–2035 | today's law | +$1,109.5B | |
| Keep the raised cap after 2029 (a page) | FY2026–2035 | today's law | +$265.3B | none found |
| End the cap (`salt_cap_repeal_current_law`) | calendar 2027–2036 | today's law | +$1,278.7B | +$916.3B ([Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction-cap/)) |
| The cap in the July 2025 law, against none after 2025 (`pl119_21_salt_cap_40k`) | FY2025–2034 | today's law | −$895.2B | −$946.2B ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/), line 20) |
| End a permanent $10,000 cap (`repeal_salt_cap`) | FY2025–2034 | the 2017 law, kept | +$1,147.9B | +$1,169.0B ([Penn Wharton](https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/lifting-the-salt-cap-budget-effect), Table 3) |
| End the deduction, with no cap after 2025 (`eliminate_salt`) | FY2025–2034 | the 2017 law, ended | −$1,641.4B | −$1,621.0B ([CBO](https://www.cbo.gov/budget-options/60939), Option 49) |

The score beside the live page is **39.5% over** Tax Foundation's, and most of that gap is
unexplained. The other three are 5.4% under, 1.8% under and 1.3% over. On the first run, before
the money counted in the fiscal year it arrives in, they were 1.2%, 3.3% and 6.8% over. Three of the
four had come out above the range written down for them then, and nothing was changed after it.

**What the scores leave out.**

- *Responses.* States might raise taxes once people can deduct more of them, which would raise
  the cost. CBO describes this and gives no size, so none is counted.
- *Itemizers after 2029.* CBO expects itemized deductions to grow faster than incomes once the
  cap falls. On its amounts, ending the cap would cost about 4% more and keeping the raised one
  about 13% more.
- *Two rules on gifts to charity.* Since 2026 itemizers deduct only gifts above 0.5% of income,
  and other people may deduct up to $1,000, or $2,000 for a couple. With both rules the cost of
  ending the cap would be 1% to 6% lower.
- *Taxes that businesses pay for their owners.* That is a way around the cap, and the 2023
  tables don't show it. For lifting the cap it is right to leave them out, because they are
  deducted already. It makes the score for ending the deduction too small.

Until 2026-12-26 a score started from what 2023's itemizers paid, kept at 2023's level in the
first year scored and growing 3% a year. Nobody started to itemize under a higher cap, the AMT
was left out, and 5% was added for a response whose size no source gives. Ending the cap came
to +$740.3B that way, and the comparison with Tax Foundation read 14.2% under.

The household calculation behind the "Who pays" table takes the limit of the year it
shows, for both of the laws it compares (`fiscal_model/distribution_laws.py`). Until
December 2026 it always started from $10,000.

The module scores four changes: ending the cap, keeping the $40,000 cap after 2029, the cap
now in law against no cap, and ending the deduction. It has no other cap level.

*The mortgage record's `annual_cost_no_limit` is read by no score, on purpose.* It is
$100.3B a year, what Treasury expected the deduction to cost over FY2018–2027 on the law
before the 2017 act ([FY2019 tables](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2019.pdf),
Table 1). That whole law had a smaller standard deduction and no SALT cap, so many more
people itemized. The limit on loan size alone is worth about $4B a year
([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)).

### Employer-Sponsored Health Insurance Exclusion

What an employer pays for a worker's health coverage is exempt from income and payroll
taxes. The site's proposal limits the income tax part, as in the third alternative of
[CBO's Option 41](https://www.cbo.gov/budget-options/62988), December 2026. From January
2030, contributions above $12,000 a year for one person or $29,100 for a family count as
income. Those limits are the median premiums of 2028, carried to 2030 with chained CPI, and
they rise with chained CPI after that. The payroll tax does not change.

`fiscal_model/employer_health_limit.py` works out

```
revenue in a fiscal year = income tax cost of the exclusion
                           × (3/4 × share of premiums above the limit this year
                              + 1/4 × share above it last year)
```

- **The cost** is JCT's, $255.1B in FY2026 rising to $327.3B in FY2030
  ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), Table 1). After 2030 it
  grows with [CBO's path for the whole exclusion](https://www.cbo.gov/publication/62539).
- **The share** comes from a lognormal curve for each kind of plan, fixed by the median and
  the 75th percentile that CBO states ($15,200 and $37,500 for the second). Premiums grow
  5% a year, faster than the limits, so the share goes from 20.4% in 2030 to 28.0% in 2035.
- **Left out**: contributions to health savings and flexible spending accounts, which CBO
  counts toward the limits, and the payroll tax on wages that replace coverage. Both make the
  score too small. Workers who would lose job-based coverage and get subsidized insurance are
  left out too, which works the other way.

It scores **−$524.8B** over FY2026–2035, all of it from FY2030 on. Over CBO's ten years the
calculator has −$656.0B and CBO −$825.7B, so it reads **20.6% under**. The same method on the
December 2024 version of the option gives −$500.9B against −$697.0B, 28.1% under.

`TaxExpenditurePolicy` still prices a limit at a premium percentile, which is what the CBO
option check runs. It also keeps the old proposal, a $50,000 cap with a typed amount of
$31.2B a year. Its own premium data gives $54.1B over ten years for that cap. No page uses it.

### Mortgage Interest Deduction

Ending the deduction raises what the deduction costs: $25.0B a year on the law before July
2025, grown 3% a year. From that comes off the 14.5% that Poterba and Sinai
(NBER working paper 14253) find is lost when homeowners sell
other assets to pay down their mortgages. It scores −$245.0B over FY2026–2035, 33.4% under
Tax Foundation's −$367.9B. JCT's newest cost is about twice as large, $53.0B in 2026
([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/)), and is not used yet. The
site has no page for this proposal. Build lists it at the published figure.

### Step-Up Basis

The site's proposal is a tax on gains at death. See [Step-Up Basis at Death](#step-up-basis-at-death) in the Behavioral Response section.

---

## Premium Tax Credits (ACA)

The `PremiumTaxCreditPolicy` module (`fiscal_model/ptc.py`) scores two changes to the credits that
lower premiums on the Affordable Care Act's marketplaces: bringing back the larger credits that
ended after 2025, and ending the credits altogether.

Before 2021 a household qualified with income between 100% and 400% of the federal poverty level.
The 2021 relief act let households above 400% qualify and lowered what everyone pays, for 2021 and
2022. The Inflation Reduction Act of 2022 extended that through 2025
([CBO and JCT, September 2025](https://www.cbo.gov/system/files/2025-09/61734-Health.pdf), p. 3).

### Bringing the larger credits back

This proposal repeats a published total. It carries $30.5B for the first year, grown with CBO's path
for the economy, an amount set to match the $350B that CBO and JCT put on it over FY2026–2035. On
the site it comes to **+$365.7B**, 4.5% over. Its scorecard row is therefore marked as tuned, and
the match says nothing about accuracy. No enrollment figure enters the score.

### Repeal — CBO's own credit path, net of its own offsets (Wave 7, PR #131)

A **repeal** of §36B no longer scores off a fitted annual. Until Wave 7,
`create_repeal_ptc` carried `annual_revenue_change_billions = 83.0`, grown 4%/yr
by the engine — and 83.0 is `1100 / (1.10 × Σ 1.04ᵗ)`, the carried −$1,100B
target run backwards through that growth factor and the inverted offset PR #119
corrected. **A fitted number wearing a baseline's clothes, and it looked fine**:
$996.5B over the window against CBO's own $959B is 3.9%, invisible to any
ten-year error metric, while being **21% low in FY2026 and 21% high in FY2028**,
because a smooth 4% ramp cannot see the cliff the ARPA/IRA expiry puts in the
credit. A ten-year total is a weak test of a path, and the app shows the annual
profile, the distributional tables and the dynamic feedback off that same series.

The static effect is now the vintage's own published annual cost:

```
static(FY) = outlays_for_the_credit(FY, vintage) + revenue_reductions(FY, vintage)
```

read from `fiscal_model/data_files/ptc/cbo_premium_tax_credit_baseline.csv`, a
transcription of **CBO and JCT publication 51298 Table 2** ("Premium tax credits
and related spending", *both* legs) for two vintages — **June 2024** (FY2024–2034)
and **February 2026** (FY2026–2036), the default, matching `CBOBaseline`'s own.
An untranscribed vintage **raises** rather than falling back to another one's
numbers, which is `corporate.cbo_receipts_by_fiscal_year`'s rule; extrapolation
outside the tabulated years is deliberately asymmetric, holding the nearest
endpoint's level below the first year rather than extrapolating a policy cliff
backwards.

The behavioral leg is CBO's own published net-to-gross, from its letter to
Chairmen Arrington and Smith (**publication 60437**, 24 June 2024, report p. 3):
$335B net against a $415B gross increase in the credit's cost, so

```
CBO_OFFSETTING_SHARE = 1 − 335/415 = 0.192771
```

**19.28% of any §36B change never reaches the deficit**, and the ratio's
denominator is exactly what Table 2 prints, which is why the two documents
compose. The module's two unsourced knobs (`adverse_selection_factor = 0.1`,
`coverage_elasticity`) are switched off on this path and left in place for every
other one — the 10% was in the wrong *place* as well as the wrong size, since
CBO's itemization carries no premium-spiral line at all: the offset is $101B of
compensation shifting into taxable wages plus $3B of employer penalties against
$21B of Medicaid and CHIP, $17B of Basic Health Program and §1332 waivers and
−$13B of other outlays. No CBO score of ending the credits on their own was found.
The closest is a line in
[CBO's July 2017 estimate](https://www.cbo.gov/system/files/115th-congress-2017-2018/costestimate/52939-hr1628amendment.pdf)
of a bill to repeal much of the act, −$530B over FY2017–2026. The
transfer — from an *extension of the enhancement* to a *repeal of the whole
credit*, in the opposite direction — is stated in the constant's own docstring
and in the row's `known_limitations`, along with the letter's footnote 4 as a
2.4pp sensitivity.

`repeal_ptc` moves **−$896.9B → −$774.1B**, 18.5% → **29.6%** against the
unchanged −$1,100B target: a **pre-registered regression**, whose whole $326B is
three published steps (the target understates its own source by $43B; vintage
and window are worth $184B; CBO's offset share against the unsourced 10% is
worth $185B). The **Repeal ACA Premium Credits** preset moves with it, with a
Decision 6 caption computed from the scored result.

**Wave D's lane H11 (2026-09-11) replaced that single transferred ratio with the
composition CBO itemizes**, and the argument is that a ratio is the wrong
*object* rather than the wrong size: the effects it aggregates are responses to
**people** moving between sources of coverage, so they scale with person-years,
while the gross scales with dollars. Each of 60437's lines is now divided by the
coverage movement it is a response of — **$2,971.43** per employment-based
person-year (the $101B of compensation shifting plus $3B of penalties over a
3.5M decline), **$4,200** per Medicaid/CHIP person-year, **$57.97** per
marketplace person-year for the Basic Health Program, §1332 waivers and other
outlays, and **$0** for a person who becomes uninsured — and applied to the
scored vintage's own subsidized marketplace enrolment from publication **51298
Table 1**, which also replaces `MARKETPLACE_DATA`'s uncited "19 million lose
coverage" with CBO's **13.4M in 2026, 11.06M on average over FY2026-2035**.
Handed 60437's own coverage vector the rates return its own **$79B**, which is
the identity check and not a fit.

The resulting share is **12.32%**, not 19.28%, and the whole of the difference is
one line of arithmetic CBO prints both halves of: a repeal's average enrollee
holds an **$8,671** credit where the extension's marginal enrollee holds the
**$5,370** of 60437 Table 3. `repeal_ptc` moves −$774.1B → **−$840.8B**,
29.6% → **23.6%**, with no constant retuned and the target unmoved, and the
preset moves with it under an extended Decision 6 caption. Two asymmetries are
**measured and deliberately not shipped**, because both move the row toward the
−$1,100B this repository refuses as a baseline projection: 60437 Table 3 puts
3.5M of the 6.9M marginal enrollees above 400% FPL against an employment-based
decline of 3.5M, so on a vintage where the enhancement has lapsed that channel's
population is absent (zeroing it gives −$996.3B, 9.4%); and 42 U.S.C.
§18051(d)(3) ties Basic Health Program funding to 95% of the credit, so a
repeal zeroes it rather than reversing +$17B. Both are in
`DestinationSplit`'s docstring and the row's `known_limitations`. See
`planning/lanes/HSD_h11_ptc_coverage.md`.

---

## TCJA Extension

The `TCJAExtensionPolicy` module (`fiscal_model/tcja.py`) prices extending the 2017
law's individual, estate and gift provisions past 2025. The July 2025 law (P.L.
119-21) made most of them permanent, so on today's law an extension adds nothing.
The score answers the question the published estimates answered in 2024: the cost
measured against a law in which they had ended.

**The score works out two laws on the same tax returns.** Keeping the 2017 law costs the
tax under the older law less the tax under the 2017 law (`fiscal_model/law_of_2017.py`).
Plan, checks and results:
[`REVIEW_law_of_2017_from_returns.md`](../planning/lanes/REVIEW_law_of_2017_from_returns.md).

1. **The returns** are the ones behind the SALT pages: the IRS's returns of 2023 in 15 income
   classes and 4 filing statuses, spread by their state and local taxes and their other
   deductions. The household file adds the children and other dependents of each class.
   Returns with less than $15,000 of income are left out.
2. **Later years** follow CBO's projection. Capital gains and dividends grow with its figures
   for them, other income with the rest of its adjusted gross income, returns with its count and
   children with its population.
3. **The older law's amounts** come from CBO's table of tax parameters. The 2017 law's are those
   of 2025, which rise with the chained CPI unless the law fixes them in dollars.
4. **Each return** takes the larger of the two deductions, pays the higher of the regular tax and
   the minimum tax, and then gets its child credit, with the refund.
5. **The parts go in one after another**, in the order CBO uses. The cost of a part is the
   difference between two steps, so another order would split the same total differently.
6. **People respond to the lower rates** as on the pages about rates: they report a little more
   income, with an elasticity of 0.25 for people in the top bracket and 0.03 for everybody else.
   No other part has a response.
7. **The money arrives** in the shares that the Joint Committee on Taxation's table of 2017 shows
   for each part (`receipts_timing.py`).

The estate tax comes from CBO's receipts under the older law and the IRS's counts of taxable
estates (`estate_receipts.py`). The incomes are those of the projection in use as long as the 2017
law still ends in it, and otherwise those of January 2025, the last one where it does. For a year
after that projection's last one, each part keeps its average growth over the last three years.

| Part | The calculator, FY2025-2034 | CRS, FY2025-2034 | The page, FY2026-2035 |
|------|-----:|-----:|-----:|
| Lower tax rates | $1,942B | $2,159B | $2,293B |
| Larger child tax credit | $665B | $735B | $752B |
| Higher AMT exemption | $1,326B | $1,357B | $1,633B |
| Larger standard deduction | $1,006B | $1,251B | $1,106B |
| Limits on itemized deductions, SALT cap included | -$1,023B | -$1,244B | -$1,273B |
| No personal exemptions | -$1,859B | -$1,718B | -$2,145B |
| Business income deduction | $700B | $684B | $834B |
| Larger estate and gift exemption | $130B | $167B | $158B |
| **Total** | **$2,887B** | **$3,391B** | **$3,358B** |

The first column runs on CBO's projection of February 2024, which the published amounts used, and
the last one on January 2025. The published amounts are from the Congressional Research Service
([R48286](https://www.congress.gov/crs_external_products/R/PDF/R48286/R48286.6.pdf), Table 1).
CBO's own total of $3,423B covers $32B of smaller provisions that the Service does not list. Parts
may not add to the totals because of rounding.

**Why the total is lower than CBO's.** A search for an error found none, and two other sources
point to the smaller figure. The Budget Lab at Yale also works from tax returns, and its income-tax
parts for fiscal 2028 to 2032 add up to $1,585B
([April 2024](https://budgetlab.yale.edu/research/full-extension-conventional-revenue-score)), where
this method has $1,618B. And CBO's tables of the two laws have the tax after credits rise from
$2,333B in 2025, under the 2017 law, to $2,717B in 2026, under the older one. Less a year of
growth, that is $280B to $290B, where this method has $294B. No document found so far explains why
the official estimate is higher.

**What is weak or left out.**

- The older minimum tax comes to $62B for 2026 here and to $76B in CBO's projection of January
  2025. The method knows only the state and local taxes, the work costs and the personal
  exemptions that this tax adds back.
- The limit on the losses of business owners is left out, and so are the smaller changes to the
  deductions for mortgages, casualty losses, moving costs and gifts.
- Nobody turns pay or a company's profits into business income to get the deduction for it.
- The $4.6 trillion usually quoted for this law also counts $605B of interest on the added debt,
  which no other score here includes, and $550B of business provisions, which the proposal does
  not extend.

### SALT cap

`keep_salt_cap=True` keeps the law's $10,000 limit. `keep_salt_cap=False` adds a last step that
takes the limit off the extended law. It comes to $1,342B over FY2026-2035, for a total of $4,700B.
CRFB's published figure for the same package and years is $5.1 trillion.

### The 2025 law's own lines

Six comparisons with the Joint Committee's table on the 2025 law (JCX-35-25) use the same method
with that law's amounts (`validation/law_of_2025_lines.py`): a larger deduction and child credit, a
deduction for older people, and an estate tax exemption of $15 million. The table does not say how
its lines were stacked. Their sizes show that the larger exemption from the minimum tax was counted
right after the rates, as in the estimate of 2024, so the comparisons count it there. That was
settled after a first run in the order in which the table lists them, when the deduction came out
37% too low and the exemptions 25%.

### History

From 2026-12-23 to 2026-12-28 the score added up what CBO, CRS and Penn Wharton had published for
each part, $3,893B for the whole law and $5,119B without the SALT cap, so its comparisons tested
nothing ([lane record](../planning/lanes/REVIEW_tcja_extension_scope.md)). Before that the module
scored the extension at $4,582B with a single factor that brought it to CBO's $4.6 trillion total,
and its parts were typed in. Against JCT's own provision rows those parts missed by 36% on average.

---

## Tariff and Trade Policy

A `TariffPolicy` (`fiscal_model/trade.py`) says which tariffs a proposal adds or ends.
`fiscal_model/tariff_model.py` prices them good by good and country by country, with the
method the Congressional Budget Office published for its own conventional tariff
estimates
([conventional-tariff-analysis-model](https://github.com/US-CBO/conventional-tariff-analysis-model),
commit `59ea68fd`). The formulas were rewritten from CBO's code, which was not run.
Plan and results: [`REVIEW_tariffs_in_force.md`](../planning/lanes/REVIEW_tariffs_in_force.md).

### What a tariff score starts from

**Five live proposals start from the tariffs in force on December 27, 2026.** Four end
some or all of the tariffs added since January 2025, and one adds two points on all
imports. **Five archived ones start from the tariffs of 2024**, when duties were $76.2B on
$3,142.3B of imports, or 2.4%.

The rest of the site measures from CBO's February 2026 baseline, which counts the
tariffs in place in November 2025: customs duties of $418B in FY2026 and about $404B a
year over FY2026-2035. On February 20, 2026 the Supreme Court struck down the ones that
rested on emergency powers, the reciprocal tariffs among them. CBO's August 2026 update
([publication 62704](https://www.cbo.gov/publication/62704)) puts deficits $0.9 trillion
larger over FY2027-2036 because of the ruling and what replaced those tariffs. So:

- a live score is a change from today's law, which already collects less than the
  baseline counts;
- an archived score is not new revenue on top of today's tariffs, and adding it to the
  baseline would count some revenue twice. `fiscal_model/policy_status.py` carries the
  phrase in `scored_against`, and the pages print it in place of the baseline's name.

`fiscal_model/data_files/trade/tariffs_in_force.csv` lists every rate with its countries,
its dates and its source: Section 232 on cars, trucks, parts, metals, lumber, furniture and
cabinets; Section 301 on 60 economies and on Brazil; Section 338 on Canada. **Left out:**
the tariffs on patented drugs, certain chips, polysilicon, drones and quartz, and the end of
the exemption for small parcels, because no public list of the goods was good enough to
price.

### The method

For each good and country, with 2024 imports `b`, the duty paid in 2024 `old` (a share of the
import value) and the added rate `a`:

1. **Price.** `p = (1 + old + 0.95 × a) / (1 + old)`. Foreign sellers absorb 5% of an added
   duty.
2. **Between countries.** Buyers of a good move toward the countries whose price rose
   least, with the elasticity σ of the good's industry.
3. **Between goods.** The same step between the goods of one industry, with σ/1.5.
4. **Between imports and American goods.** An industry's imports fall as they get dearer,
   with σ/2.
5. **The response builds up.** σ is multiplied by a path that starts at about a third and
   reaches one after ten years.
6. **Growth.** Without the change, imports grow as CBO projected in January 2025, before the
   new tariffs, for six kinds of goods.
7. **Duty.** `a × (imports left)`, less `old × (imports lost)`: the older duty is no longer paid
   on goods that no longer come.
8. **Other taxes.** The Joint Committee's yearly share for lower income and payroll taxes comes
   off.
9. **Fiscal years.** A fiscal year is 70.24% of its own calendar year and 29.76% of the one
   before.

| Input | Value | Source |
|---|---|---|
| Imports and duties by good and country | 2024; 11,289 goods, 221 countries | CBO's tariff model (Census data), without returned American goods and military goods, as CBO has it |
| Duty absorbed abroad | 5% | CBO's tariff model |
| Elasticity between countries, by industry | 1.74 to 13.32 over 108 industries; 5.36 on average | CBO's tariff model |
| Between goods; between imports and American goods | σ/1.5; σ/2 | CBO's tariff model |
| Size of the response | 0.40 in 2026 and 1 from 2034 for the tariffs in force; 0.36 in its first year and 1 in its tenth for a new tariff | CBO's tariff model, after [Boehm, Levchenko and Pandalai-Nayar (2023)](https://www.aeaweb.org/articles?id=10.1257/aer.20210225) |
| Income-and-payroll offset | 24.7% in 2026, 24.1% in 2035 | Joint Committee on Taxation, published in CBO's tariff model |
| Lists of goods and exemptions | through December 7, 2026 | the Yale Budget Lab's [tariff-rate-tracker](https://github.com/Budget-Lab-Yale/tariff-rate-tracker), commit `77c52c33` |

`scripts/build_tariff_tables.py` builds the tables from the two repositories at those commits,
with a SHA-256 for every file. No input is set to reach a published score.

**What CBO's code does not settle for today's tariffs**, and what this method does:

- Today's metals tariffs took the place of the 2018 ones, so only what was added counts.
- The July 2026 tariffs replaced tariffs of about the same size, so buyers' response to them
  runs from 2025. A new tariff starts its path in the January it begins.
- What enters free under the agreement with Canada and Mexico is what importers claimed in
  March to August 2026. Cars from the two countries pay on the part not made in the United
  States, 50% and 65% of their value.
- For codes exempt only as aircraft parts or as drugs, 90% and 50% of the imports are taken to
  qualify. Yale's tracker assumes the same shares.
- The July 2026 tariffs leave out goods that pay a Section 232 tariff. They are assumed to stay
  off those goods once that tariff ends. If they did not, ending the metals tariffs would cost
  $377.7B instead of $506.0B, and ending the car, truck and parts tariffs $197.7B instead of
  $340.3B.

### The ten scores and what they are made of

Fiscal years 2026 to 2035, $ billions of tariff revenue. "Owed" is the duty on the imports there
would be if nobody changed what they buy.

| Proposal | Owed | Lost as buyers switch | Lost in other taxes | Net |
|---|--:|--:|--:|--:|
| `tariffs-end-added-since-2025` | -3,166.0 | -1,125.0 | -498.1 | -1,542.8 |
| `tariffs-end-60-economies` | -1,074.2 | -230.4 | -205.9 | -638.0 |
| `tariffs-end-metals` | -1,155.5 | -486.1 | -163.4 | -506.0 |
| `tariffs-end-vehicles` | -726.4 | -276.2 | -109.9 | -340.3 |
| `tariff-all-imports-2pt` | 674.6 | 87.2 | 143.3 | 444.1 |
| `tariff-universal-10pct` (archived) | 3,773.7 | 623.3 | 768.4 | 2,382.0 |
| `tariff-china-60pct` (archived) | 2,489.7 | 1,593.5 | 219.2 | 677.0 |
| `tariff-auto-25pct` (archived) | 1,037.1 | 485.4 | 134.8 | 416.9 |
| `tariff-steel-aluminum-25pct` (archived) | 278.5 | 86.2 | 47.0 | 145.4 |
| `tariff-reciprocal` (archived) | 5,187.4 | 2,026.9 | 771.6 | 2,388.9 |

The headline is this net, the **conventional** score. The view with economic feedback adds what CBO
expects tariffs to do to output, and the interest on the added debt
([how](#tariffs-cbos-own-estimate)).
**No score includes retaliation by other countries.**

### Checks

- With CBO's inputs for November 2025 the method gives CBO's own revenue back in every year,
  $2,380.6B in all (`scripts/check_tariff_method.py`). That shows the formulas are CBO's. It says
  nothing about whether they are right.
- At today's rates it puts customs duties at $24.5B a month in 2026. The Treasury collected $25.6B
  in November.
- Ten scores are set beside a published one, on that document's years ([`VALIDATION.md`](VALIDATION.md)).
  Most come out above it. Tax Foundation loses more of the imports early. It also takes 29% off
  its duties, for other taxes and for how tariffs act on each other, where the Joint Committee's
  share for other taxes is 24%. For the metals tariffs, where rates are highest, that leaves this
  method 67% above it. Its total for all the tariffs counts some that this method leaves out. On
  the ones both count, the gap would be about 19%, where the totals are 8.7% apart.

### What households pay (shown, not scored)

The API, the classroom exercise and the older app show an average cost per household: 60% of the
duties owed, divided by 130 million households. It is not split by income.

The 60% is this calculator's own assumption (`trade.CONSUMER_SHARE`). The paper once cited for it
gives no such share: Cavallo, Gopinath, Neiman and Tang (2021) find that ten points of tariff raised
prices at two large retailers by about 0.4% within a year
([working paper](https://www.nber.org/papers/w26396.pdf), Table 4). A later paper puts the
share for the 2025 tariffs at 20% after about six months ([Cavallo, Llamas and Vazquez
2025](https://www.nber.org/system/files/working_papers/w34496/w34496.pdf)). CBO expects
more. In its [February 2026 Outlook](https://www.cbo.gov/publication/62105) (Box 2-1,
p. 30), importers pass on 70% of the rise in import prices in the near term, and consumer
prices rise by 95% of the tariffs' cost once domestic competitors raise theirs too.

The cost of retaliation beside it is another assumption: other countries answer with tariffs on
American exports that are 30% as large (`trade.RETALIATION`).

### What is left open

A "Who pays" table for tariffs, the tariffs in the list above that could not be priced, and a view
of the economy in which a tariff changes what the country produces.

---

## IRS Enforcement

Money for the IRS costs something and brings in more than it costs. A score has both
sides: the money as spending and the extra tax as revenue (`IRSEnforcementPolicy`,
`fiscal_model/enforcement.py`).

### CBO's method

CBO described how it estimates the extra tax in February 2024 ([*How Changes in Funding for
the IRS Affect Revenues*](https://www.cbo.gov/publication/60037), Box 1). The module uses the
box's numbers as they stand:

| Rule | Amount |
|---|---|
| Total return on a dollar for enforcement, or for the operations that support it | $6.40, over several years. It includes what audited people pay in later years and a modest amount from people who are not audited |
| For every 10% that this spending rises above a base of about $10 billion | the return falls 10% |
| Each year after 2026, as taxpayers adapt | it falls 3% |
| For every 8% that spending on services and modernization rises above a base of about $3 billion | it rises 5% |
| New staff | 25% of the full return in the first year, 75% in the second, all of it from the third |
| Once the money has run out | about half of what earlier work would still have brought in is collected |

The return depends on the level of spending, so each layer of money has its own, and the
calculator adds the layers up:

```
work(y)    = 6.40 × 0.97^(y − 2026) × 1.05^(ln(H/H₀) / ln 1.08) × layers(y) × trained(y)
layers(y)  = ∫ min(1, (a/A₀)^(ln 0.9 / ln 1.1)) da, from A to A + the extra money
revenue(t) = Σ over y ≤ t of collected(t − y) × work(y)
score(t)   = money(t) − [revenue(t) with the change − revenue(t) without it]
```

`A` is what the yearly appropriations pay for enforcement and its support, `H` is all the
money for services and modernization, and `A₀` and `H₀` are the bases. The decline starts
after 2026, and the services term counts only above its base. `collected(n)` is the share of
a year's work that is collected `n` years later. It is read off the report's Table 2:
35.8%, 18.3%, 10.7% and 8.0% in the first four years and 27.2% after them. What the IRS
will spend under current law comes from CBO's baseline, by account
(`fiscal_model/data_files/irs_funding/`).

### Three points the report leaves open

The report does not say whether the two bases rise with the yearly appropriations, whether
the 10% compounds, or whether money taken back was paying for trained staff. That makes
eight combinations. The module uses the one closest to the report's own three examples,
which it misses by 4.7% on average. The other seven miss by 9.6% to 37.6%. Each IRS page
gives the range that all eight would produce.

### How it compares

Six other CBO estimates print the money and the extra tax year by year. The module's extra
tax is 12.9% away from them on average and 27.4% at most
(`python scripts/irs_funding_tests.py`). The two largest gaps are with CBO's July 2020
estimates, which left out what people pay because others are audited. The method is CBO's,
so this shows that its rules are applied the way CBO applies them. It says nothing about
whether they are right.

| Scorecard row | Years | Money | Extra tax | After the cost | Published |
|---|---|--:|--:|--:|---|
| `ira_enforcement`, the 2022 law's money | FY2022–2031 | $79.6B | $187.1B | −$107.5B | CBO, −$100.8B |
| `double_enforcement`, the President's 2025 plan | FY2025–2034 | $104.3B | $269.8B | −$165.5B | the FY2025 budget, −$236.7B |
| `irs_money_restored`, a Senate bill (S. 4298) | FY2026–2035 | $83.7B | $187.4B | −$103.7B | Committee for a Responsible Federal Budget, −$200B to −$100B |

The budget's figure is higher because the Treasury expected more tax from a dollar for the
IRS. [Its own table](https://www.govinfo.gov/content/pkg/BUDGET-2025-PER/pdf/BUDGET-2025-PER-5-3.pdf)
has taking back $20.2 billion of the 2022 law's money lose $126.6 billion through 2034,
where CBO's report has $20 billion lose $43.6 billion.

### What is left out

- A larger effect on people who are not audited. The Budget Lab at Yale gives it much
  more weight than CBO does. In 2025 it
  [multiplied the tax from audits by 2.5](https://budgetlab.yale.edu/research/revenue-and-distributional-effects-irs-funding)
  to count it, and it puts the Senate bill at
  [about $998 billion](https://budgetlab.yale.edu/research/budgetary-effects-increased-irs-funding)
  over 2026–2035 after its cost.
- Changes in how many people the IRS employs that do not come from its funding.
- Laws passed after CBO's projection. The pages start from its February 2026 projection,
  and Congress took back another $11.7 billion of the 2022 law's money on February 3, 2026.

The plan and its outturn are in `planning/lanes/REVIEW_irs_funding.md`.

---

## Drug Pricing and Pharmaceutical Policy

`DrugPricingPolicy` (`fiscal_model/pharma.py`) scores changes in what prescription drugs
cost, mostly through Medicare. It counts only the part of a change that reaches the
federal budget, and only what a proposal adds to today's law. Each design has an amount
for every fiscal year. Negotiated prices and the insulin cap start in January, so a fiscal
year takes three quarters of its own calendar year and one quarter of the year before.

| Page | What it scores | FY2026–2035 |
|---|---|--:|
| Expand Drug Negotiation | 50 drugs a year from 2029, where the law allows up to 20 | −$76.5B |
| Insulin Cap for Private Insurance | $35 a month from January 2028 | +$1.2B |
| International Reference Pricing | Medicare pays no more than 120% of the average price abroad | −$577.3B |
| Drug Negotiation and Insulin Package | the first two together | −$75.3B |

The four pages are in the site's group of illustrative figures, and no input is set to
match a published score. Every input is transcribed with its document, page and URL in
`fiscal_model/data_files/pharma/drug_pricing_incidence.csv`. The plan and the results of
the December 2026 change to today's law are in
`planning/lanes/REVIEW_drug_pages_todays_law.md`.

### Medicare Drug Negotiation

The 2022 Inflation Reduction Act sets negotiated prices for 10 drugs in 2026, up to 15
more in 2027, up to 15 more in 2028 and up to 20 more in each later year, about 180 by
2035. The proposal negotiates 50 drugs a year from 2029 on and drops the law's wait of 7
years after approval (11 for biologics). The saving comes from the drugs it adds, 210 of
them by 2035:

```
Saving per calendar year = Medicare spending on the added drugs
                           × 20.6%         # saved per dollar of spending, rounds two and three
                           × 77.6%         # federal share of a cut in Part D drug costs
                           × (1 − 0.2%)    # drugs that would no longer be developed (CBO)
```

- **Which drugs.** Medicare negotiates the drugs it spends the most on first, so each drug
  an expansion adds saves less. The calculator reads that decline from the spending that
  the Centers for Medicare & Medicaid Services published for its three rounds: $56.2B on
  10 drugs, $41B on 15 and $27B on 15. A curve through the three points matches each one
  within 2%. It has two faults that pull in opposite directions. It holds spending at its
  2023 to 2025 level, which makes the saving too small. It also gives the smallest drugs
  more spending than they have, which makes the saving too large: on the curve 390 drugs
  would cost $370B a year, and Medicare spent
  [$350B](https://www.kff.org/medicare/key-facts-about-medicare-drug-price-negotiation/) on
  all its Part B and Part D drugs in 2024.
- **What negotiation saves.** The second and third rounds together saved $14.0B on $68.1B
  of spending, or 20.6 cents per dollar. That is after taking off the discounts that
  manufacturers stop paying once a drug has a negotiated price. The first round saved 10.7
  cents per dollar. Its ten drugs already carried larger rebates, so the later rounds are
  the better guide to the drugs that come next.
- **Whose money it is.** The 77.6% is built from Medicare's payments to drug plans, weighted
  for the benefit as redesigned in 2025 (MedPAC, March 2025). Enrollees keep the rest through
  lower premiums and cost sharing.

The score is −$76.5B over FY2026–2035: nothing before fiscal 2029, $3.9B in that year and
$15.7B in 2035. No published score of this design was found. The closest figure, a saving
of $160B over FY2024–2033 in the President's FY2024 budget, does not say how many drugs it
covers. Over those years this design saves $46.2B, all of it from 2029 on. The $237B often
quoted for negotiation is CBO's total for the law's whole drug-pricing title.

**A check on the law's own program.** Priced the same way, with the first three rounds at
the savings Medicare published, the 2022 law's program comes to −$94.9B over FY2022–2031.
CBO's estimate of September 2022 was
[−$98.5B](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf) (Table 1, section
11001), so the calculator is 3.7% under. The result had been worked out by hand before the
comparison was registered, and it does not show that the price cuts are right. CBO expected
prices to fall by about half when it made that estimate. In
[July 2026](https://www.cbo.gov/publication/62549) it expected cuts of 25% to 50%. It also
raised its projection of spending on the drugs that are likely to be chosen, and it gave no
new total.

Two rules of the program are not modeled. A drug leaves it once a generic or a biosimilar
competes with it, and the July 2025 law widened the exception for drugs that treat rare
diseases. Medicare's list of drugs for 2029 is due by February 1, 2027, so a law passed
after that would start later than the page has it.

### Part D Costs

The module can price two more changes. No proposal on the site uses either of them.

The first is a discount that manufacturers pay on brand-name drugs in Part D. It takes the
program's $281B of drug spending, keeps the 80% that goes to brands less the 23% already
returned as rebates, and counts the federal share. A 10% discount is $281B × 57% × 10% ×
77.6%, about $12.4B a year. The package page included one until December 26, 2026, although
it is already law: since January 2025 manufacturers have paid 10% in the first phase of Part
D and 20% above the out-of-pocket limit
([CMS](https://www.cms.gov/newsroom/fact-sheets/final-cy-2025-part-d-redesign-program-instructions-fact-sheet)).

The second is a lower yearly limit on what an enrollee pays. The Department of Health and
Human Services estimates that the law's $2,000 limit saves enrollees $7.2B in 2025. Without
the law the same people would have paid $14.3B, which is what a limit of zero would move to
the plans. The calculator draws a straight line between the two amounts and charges the
budget 74.5% of the cost that moves, so a lower limit adds to the deficit.

### Insulin Cap

A limit of $35 a month on what a patient pays for insulin is a **cost-sharing** cap. The
drug costs the same, and part of the patient's cost moves to the insurer. Medicare has had
this cap since January 2023, under the Inflation Reduction Act, so the page scores one for
private insurance alone. It starts in January 2028, the date in the INSULIN Act of 2026
(S. 4189). Insurers pass the cost on in premiums, and employer premiums are not taxed, so
the government collects less income and payroll tax:

```
Lost tax per calendar year = what Part D patients would have saved under the cap ($734M, 2020)
                             × insulin users with private insurance / with Medicare (33% / 52%)
                             × income and payroll tax lost on higher premiums (32%)
```

That is about $0.15B a year, or **+$1.2B** over FY2026–2035, and it is booked as lower
revenue. The $734M and the shares of insulin users are from HHS ASPE, *Report on the
Affordability of Insulin*, and the 32% is from CBO budget option 58627. Extra insulin use is
not modeled. Neither is growth in insulin spending, because the $734M is a single 2020
figure held flat.

Two CBO estimates from 2022 are set beside the method:

- **Private insurance alone.** The Senate's INSULIN Act of 2022 had a similar cap from
  January 2023. CBO put its private-insurance part at **+$7.3B** over FY2023–2032: $0.508B
  of outlays and $6.779B of lost revenue
  ([publication 58299](https://www.cbo.gov/publication/58299)). The calculator gives +$1.5B
  on those years, 80% under. Part of the gap is the policy, because that bill also certified
  insulins and barred rebates on them, which CBO said would raise premiums. The rest is the
  calculator, which has no figure for what people with private insurance would save and
  scales Medicare's.
- **Medicare and private insurance together.** H.R. 6833 capped both, a few months before
  the Inflation Reduction Act. CBO put it at **+$11.4B** over FY2022–2031: $6.566B of outlays
  and $4.793B of lost revenue ([publication 57957](https://www.cbo.gov/publication/57957)).
  The calculator gives +$7.0B over FY2025–2034, 39% under. Medicare's part there is the
  $734M times Medicare's 74.5% share of the basic benefit (MedPAC, *Report to the Congress:
  Medicare Payment Policy*).

*Prior specification, corrected 2026-12-26:* the page scored the cap for Medicare and private
insurance together, +$7.0B, although about $5.5B of that was already law, and booked all of
it as spending.

*Prior specification, corrected 2026-09-01:* the module booked the whole
`($6,000 − $420) × 8.4M` retail differential as a federal outlay reduction, and
extending the cap to private insurance *raised* the modeled federal saving 2.5×.

### International Reference Pricing

The proposal limits what Medicare pays for a brand-name drug to 120% of the average price
in other OECD countries. It is scored on a **net-price, brand-only, federal-share** basis. US
unbranded generics are *cheaper* than the OECD comparison (67% of comparison-country prices)
and cannot contribute savings, so only brand molecules are referenced; and the price ratio
applied is RAND's **net** brand ratio of **3.08** — US brand-name originator
prices at 422% of 33 OECD comparison countries before rebates, less a 37.2%
gross-to-net adjustment (RAND RR-A788-3 / ASPE, *International Prescription Drug
Price Comparisons: Estimates Using 2022 Data*, February 2024). The base is Part D
gross spending net of the 23% manufacturer-rebate share and restricted to the
80% brand share, plus Part B drug spending, each times the federal share of its
program.

*Prior specification, corrected 2026-09-01:* RAND's **gross list-price** all-drug
ratio (2.56) was applied to a **net** Part B + D base with no rebate adjustment
and no brand/generic split.

The cap reaches only the 87% of brand-name sales that have a foreign price to compare with
(RAND's coverage tables), and 3.8% comes off for drugs that would never reach the market
(CBO's letter on H.R. 3, October 2019). That comes to $801.0B over FY2026–2035, which was
the page's score until December 26, 2026. The prices that Medicare negotiates under the 2022
law already save about $224B of it, so the score is now −$577.3B. The closest published
figure is CBO's $456B over 2020–2029 for H.R. 3 (publication 55936), which covered selected
drugs only and came before the 2022 law.

**What it leaves out.** People would use more of a drug whose price falls, and the module
does not model that, because no usable published estimate of the response was found. Drug
spending is held at its 2023 level, $281B in Part D before rebates. MedPAC puts 2025 at
[$351B](https://www.medpac.gov/wp-content/uploads/2026/09/Tab-C-Part-D-Sept-2026.pdf), so
the score is low on that account.

---

## State-Level Modeling

The state module (`fiscal_model/models/state/`) works out federal and state income tax
together for the ten largest states: California, Texas, Florida, New York, Pennsylvania,
Illinois, Ohio, Georgia, North Carolina and Michigan. More than half of the US population
lives in them.

### Architecture

```
FederalStateCalculator
    ├── MicroTaxCalculator (federal)        # The household calculator described above
    └── StateTaxDatabase → StateTaxProfile  # 2025 rates, brackets, deductions, exemptions
compute_salt_lift                           # Federal cost of ending the SALT cap in one state
```

### State Tax Calculation

```
State taxable income = federal AGI − the larger of the state's standard deduction
                                     and its personal exemption
State tax            = one flat rate, or the state's brackets for the filing status
```

The rates are the Tax Foundation's for 2025. State credits, add-backs and other state rules
are left out. Texas and Florida have no income tax. The rate curves on the site's States
page are for one single filer with wages only and no children, at incomes from $10,000 to
$1 million.

### The SALT Cap by State

The federal limit on the state and local tax deduction is $40,000 in 2025 and rises 1% a
year through 2029. It shrinks with income above $500,000, never below $10,000, and returns
to $10,000 for everyone in 2030. `compute_salt_lift` works out what ending the limit would
cost the federal government in one state. It takes that state's own deductions in ten income
classes from IRS data for tax year 2022, finds how much more each class could deduct, and
values it at the class's federal tax rate. The States page prints the result under the 2025
limit and again under the $10,000 limit of 2030.

### Coverage and Limitations

- **Ten states only.** Every other state is missing.
- **Local income taxes** are not modeled. New York City, Philadelphia and Ohio's cities have
  them, and the module marks those three states.
- **2022 deductions.** The deductions by state are not aged to later years, and people who
  would start to itemize are not added. The two SALT pages for the whole country do both, so the
  figures by state are too low to set beside them.
- **An older method in the old app.** The Streamlit app's State tab still uses
  `compute_salt_interaction`, which follows one average itemizer per state. The average itemizer
  deducts less than $40,000 in all ten states, so that method would find that today's limit
  changes nothing. The tab measures from the $10,000 limit of 2018 to 2024 instead.

---

## Overlapping Generations Model

`OLGModel` (`fiscal_model/models/olg/`) is an Auerbach-Kotlikoff model of 55 age groups,
from 21 to 75. People work until 65, save for retirement and leave no bequests. The model
finds the long-run economy under a change in taxes or benefits, the path to it over 75
years, and what each generation gains or loses. The site's Generations page, `POST /olg` and
the older app use it. It is separate from the ten-year scores.

It was rebuilt in December 2026. Until then this section said that a faulty starting point
mattered for the size of the results and not for their direction. That was wrong, and
[Before December 2026](#before-december-2026) says for whom.

### Production

```
Y = K^0.35 × L^0.65
w = 0.65 × Y / L            # wage
r = 0.35 × Y / K − 5%       # real return, after depreciation
```

The population grows 0.5% a year and wages 1.5%, so the whole economy grows 2.0% a year when
nothing changes. Hours of work are fixed by age. A tax therefore changes output only through
how much people save.

### Households

People plan their spending over the years they have left, and they know the wages, returns
and taxes that a change will bring. With a discount factor of 1.0186 and a risk aversion of
1.5, spending grows at a steady rate:

```
c(next year) / c(this year) = [1.0186 × (1 + r × (1 − capital tax rate))]^(1/1.5)
```

That is 4.4% a year at the starting point. Earnings rise with age until 47 and then fall, and
everyone's wage grows 1.5% a year.

Households' savings are the capital stock and the government's debt together. Both earn `r`,
and the tax on capital income falls on both.

The discount factor is set so that the capital stock is three times GDP before any change.
With 0.96, the value used until December 2026, it would be 1.7 times GDP. A value above 1
means that people weigh later years more than earlier ones. People here know that they live
to 75, leave nothing behind and see their wages grow, so they save as much as Americans do
only if later years weigh heavily. Other models of this kind that aim at a capital stock also
end up near 1: 1.001 in
[Conesa, Kitao and Krueger](https://sagirikitao.github.io/mywebsite/ConesaKitaoKrueger_2009_AER.pdf),
1.004 in [Nishiyama and Smetters](https://www.nber.org/papers/w11622.pdf) and up to 1.026 in
[İmrohoroğlu, İmrohoroğlu and Joines](https://www.minneapolisfed.org/research/dp/dp136.pdf).

### Government

```
taxes on wages, payroll and capital income
    = purchases + Social Security benefits + (r − 2.0%) × debt
```

The debt grows 2.0% a year whatever a reform does. The general tax on wages is set each year
so that taxes cover the rest. A reform that raises money lowers it, and one that costs money
raises it. No reform is paid for by borrowing.

**A change in the payroll tax rate alone changes nothing in this model.** The general tax on
wages moves by the same amount the other way, and both fall on the same wages. The site's
page has no control for the payroll tax for that reason. `POST /olg` still accepts the rate.

### What Goes In

| Input | Value | Where it comes from |
|---|--:|---|
| Capital stock | 3.0 times GDP | BEA's fixed assets, private and government, housing included, were worth 3.0 times GDP in 2015 to 2019 and 3.1 times in 2024 ([assets](https://fred.stlouisfed.org/data/K1TTOTL1ES000), [GDP](https://fred.stlouisfed.org/data/GDPA)). The [Penn Wharton Budget Model](https://budgetmodel.wharton.upenn.edu/model-docs/OLGDocumentation.pdf) aims at 3.0 as well (p. 55) |
| Discount factor | 1.0186 | set by the line above |
| Capital's share of output | 0.35 | shared with the [supply channel of a corporate rate change](#capital) |
| Depreciation | 5% a year | shared with the same channel. BEA's is about 5.5% of the stock at the start of the year ([depreciation](https://fred.stlouisfed.org/data/M1TTOTL1ES000)) |
| Government purchases | 17.5% of GDP | federal, state and local governments together bought 17.4% of GDP in 2025 ([federal](https://fred.stlouisfed.org/data/A823RE1A156NBEA), [state and local](https://fred.stlouisfed.org/data/A829RE1A156NBEA)) |
| Government debt | 99% of GDP | CBO, February 2026: 99.5% at the end of fiscal 2025 |
| Payroll tax, both shares | 12.4% | the law |
| Social Security benefit | 40% of the average wage | a medium earner who retires at 67 gets about 40% of career earnings ([2026 Trustees Report, Table V.C7](https://www.ssa.gov/oact/TR/2026/V_C_prog.html)) |
| Tax on capital income, corporate and individual together | 30% | **assumption.** CBO puts the marginal federal rate on new investment at 12% in 2026 and 14% in 2036 (publication 53724). [Trabandt and Uhlig](https://nber.org/system/files/working_papers/w15343/w15343.pdf) have an average of 36% for 1995 to 2007, all governments together |
| Growth of wages | 1.5% a year | **assumption** |
| Growth of the population | 0.5% a year | **assumption**, about twice the 0.24% that the Social Security actuaries expect from 2025 to 2055 ([Table V.A3](https://www.ssa.gov/oact/TR/2026/V_A_demo.html)). With wages it makes the economy grow 2.0% a year. [CBO](https://www.cbo.gov/publication/62105) has potential GDP growing 2.1% a year to 2030 and 1.8% after |
| Risk aversion: how strongly people resist uneven spending | 1.5 | **assumption** |
| Earnings by age | a curve that peaks at 47 | **assumption.** Against BLS's [median weekly earnings](https://www.bls.gov/news.release/wkyeng.t03.htm) it is about 20% high at ages 21 to 24, within 2% from 25 to 54 and 5% low from 55 to 64 |

### Where It Starts

These figures follow from the inputs and were not set to anything. Two of them come out close
to published figures, and one does not:

| | Model | For comparison |
|---|--:|---|
| Social Security benefits | 5.7% of GDP | CBO, February 2026: 5.2% in 2026 and 5.9% in 2036 |
| Taxes on wages, payroll tax included | 30.5% | 28% on average from 1995 to 2007, in Trabandt and Uhlig |
| Interest on the debt | 6.6% of GDP | CBO, February 2026: 3.3% in 2026 and 4.6% in 2036 |

Interest comes out too high because the government pays the same return as capital earns,
6.7% after inflation. CBO's figures include inflation, so the gap is wider than the table
shows.

Consumption is 61.5% of GDP, purchases 17.5% and investment 21.0%. They add up to output at
the start and in every year of a path, and a test checks it.

### What a Change Does

Each row changes one rate. The first table has the economy, in percent, with the return in
percentage points:

| Change | GDP, year 10 | GDP, year 30 | GDP, long run | Capital, long run | Return, long run | Taxes on wages, long run |
|---|--:|--:|--:|--:|--:|--:|
| Tax on capital 25% | +0.48 | +0.81 | +0.87 | +2.51 | −0.19 | 32.4% |
| Tax on capital 35% | −0.51 | −0.88 | −0.96 | −2.72 | +0.21 | 28.5% |
| Benefit 35% of the average wage | +0.62 | +1.00 | +1.06 | +3.06 | −0.23 | 29.2% |
| Benefit 45% of the average wage | −0.60 | −0.98 | −1.04 | −2.94 | +0.23 | 31.7% |

The second has the gain or loss of people by year of birth. It is the percentage change in
spending, the same in every year they have left, that would be worth as much to them as the
reform:

| Change | Born 1960 | Born 1980 | Born 2005 | Born 2040 | First year of birth with the other sign |
|---|--:|--:|--:|--:|--:|
| Tax on capital 25% | +1.22 | +0.65 | −0.71 | −0.50 | 1993 |
| Tax on capital 35% | −1.22 | −0.68 | +0.63 | +0.42 | 1994 |
| Benefit 35% of the average wage | −3.74 | −0.77 | +0.76 | +0.99 | 1992 |
| Benefit 45% of the average wage | +3.72 | +0.72 | −0.80 | −1.04 | 1991 |

**A lower tax on capital raises GDP and still leaves later generations worse off.** People
save more, so the capital stock and wages rise and the return on capital falls. But the
budget has to balance, and the tax on wages rises by 1.9 points. For someone who starts work
long after the change, the higher wage alone is worth 0.8% of lifetime spending and the
higher return after tax 1.2%, while the higher tax on wages costs 2.6%. All of it together is
a loss of 0.5%. People of 34 and older in 2026 gain, because they have more savings and fewer
years of work ahead.

An early model of this kind points the same way.
[Auerbach, Kotlikoff and Skinner](https://www.nber.org/papers/w0819.pdf) (1981) replaced an
income tax with a tax on wages alone, which takes the tax off capital. Capital rises, people
who had been adults for about 18 years or more gain, and every later generation loses, almost
14% in the long run (pp. 26 and 27).

### How Far the Results Depend on the Assumptions

Each row changes one assumption and sets the discount factor again, so that the capital stock
is three times GDP or what the row says. The figures are for the long run, in percent. "New
worker" is the gain or loss of someone who starts work then. The first figure of each pair is
for the lower rate:

| Assumption | GDP, tax on capital 5 points lower / higher | New worker | GDP, benefit 35% / 45% | New worker |
|---|--:|--:|--:|--:|
| As built | +0.87 / −0.96 | −0.50 / +0.41 | +1.06 / −1.04 | +1.00 / −1.05 |
| Capital stock 2.5 times GDP | +1.26 / −1.40 | −0.73 / +0.59 | +0.94 / −0.92 | +1.53 / −1.55 |
| Capital stock 3.5 times GDP | +0.56 / −0.61 | −0.29 / +0.24 | +1.12 / −1.10 | +0.53 / −0.59 |
| Risk aversion 1.0 | +1.23 / −1.35 | −0.41 / +0.31 | +0.75 / −0.74 | +0.94 / −0.97 |
| Risk aversion 2.0 | +0.55 / −0.62 | −0.57 / +0.48 | +1.34 / −1.31 | +1.06 / −1.12 |
| Risk aversion 3.0 | 0.00 / −0.04 | −0.71 / +0.61 | +1.80 / −1.77 | +1.14 / −1.25 |
| Tax on capital 15% at the start | +0.71 / −0.78 | −0.84 / +0.76 | +0.96 / −0.95 | +1.29 / −1.33 |
| Tax on capital 20% at the start | +0.76 / −0.84 | −0.72 / +0.64 | +0.99 / −0.97 | +1.19 / −1.23 |
| Tax on capital 36% at the start | +0.94 / −1.04 | −0.36 / +0.26 | +1.11 / −1.09 | +0.91 / −0.95 |
| Population grows 0.2% a year | +0.87 / −0.96 | −0.55 / +0.46 | +1.13 / −1.11 | +1.18 / −1.23 |
| Population grows 1.0% a year | +0.87 / −0.96 | −0.40 / +0.32 | +0.96 / −0.94 | +0.74 / −0.78 |
| Wages grow 1.0% a year | +0.88 / −0.97 | −0.58 / +0.49 | +1.04 / −1.02 | +1.17 / −1.21 |
| Wages grow 2.0% a year | +0.86 / −0.95 | −0.41 / +0.32 | +1.08 / −1.05 | +0.82 / −0.87 |
| The same earnings at every age | +0.91 / −1.00 | −0.46 / +0.37 | +1.05 / −1.02 | +1.00 / −1.04 |
| People live to 85 | +0.94 / −1.04 | −0.74 / +0.63 | +1.89 / −1.81 | +2.19 / −2.35 |
| No government debt | +1.00 / −1.09 | −0.37 / +0.29 | +0.91 / −0.89 | +0.87 / −0.90 |
| Debt 50% of GDP | +0.95 / −1.04 | −0.43 / +0.34 | +0.98 / −0.95 | +0.93 / −0.97 |
| Debt 150% of GDP | +0.77 / −0.86 | −0.59 / +0.49 | +1.17 / −1.15 | +1.09 / −1.15 |
| Capital's share 0.30 | +0.62 / −0.67 | −0.22 / +0.18 | +0.99 / −0.96 | +0.53 / −0.59 |
| Capital's share 0.40 | +1.12 / −1.26 | −0.93 / +0.76 | +1.15 / −1.13 | +1.45 / −1.48 |
| Depreciation 5.5% a year | +0.79 / −0.87 | −0.43 / +0.35 | +1.07 / −1.05 | +0.86 / −0.91 |

New workers lose from a lower tax on capital, gain from a higher one and gain from a lower
benefit in every row. The size is less certain. What the tax on capital does to GDP depends
most on risk aversion: at 3.0 it does next to nothing. What a benefit does depends most on
how long people live.

### Generational Accounts

```
account = Σ_k (taxes paid k years from now − Social Security received k years from now)
              / (1 + r)^k
```

The sum runs over the rest of a person's life, along the path and from the savings that the
generation has when the reform starts. `r` is the return before the reform on both sides of
the comparison, so a change in the account comes from taxes and benefits alone. The page
shows accounts as a percentage of what a new worker earns over a lifetime. Without a reform a
new worker's account is 35.9% of that. The method follows Auerbach, Gokhale and Kotlikoff
(1991).

An account leaves out what a reform does to wages and to the return on savings, so it can
point the other way from the gain or loss above. After a cut in the benefit to 35%, people of
35 to 45 pay less and still lose.

### What It Leaves Out

- **Hours of work are fixed**, so a tax on wages has no effect on how much people work.
- **Capital and government debt pay one return**, which is why interest is too high.
- **No reform is paid for by borrowing.** The tax on wages always balances the budget.
- **Everyone lives to 75**, nobody leaves a bequest, and each generation has one kind of
  household. The model says nothing about rich and poor within a generation.
- **All savings stay in the country**, and none come from abroad.
- **No Medicare**, and no control for the retirement age.

The site's page offers the tax on capital income, from 5% to 60%, and the benefit, from 0% to
80% of the average wage. Every setting has one long run and a path to it. The plan for the
rebuilt model, with the figures it was expected to give, is in
`planning/lanes/REVIEW_generational_model.md`.

### Before December 2026

The discount factor was 0.96 and was not set to any target. The model started with a capital
stock of 2.15 times GDP, a return of 11.3% and debt of 135% of GDP, where its own code asked
for 3.0, 4% to 5% and 99%. About 9% of output had no use in its accounts, and nobody held the
government's debt. When interest rates fell, the government paid less interest and nobody
received less, so taxpayers got a gain that cost no one anything.

This gave the wrong direction for two groups:

- **Later generations, for a change in the tax on capital.** These were people born from 2014 on
  for a rate of 25% and from 2011 on for a rate of 35%. Over the rates the page offers, the
  year ran from 2024 for the lowest to 1998 for the highest. The model had them gaining from
  a cut and losing from a rise, and it is the other way round.
- **People born from 1978 to about 1991, for a change of 5 points in Social Security
  benefits.** The model had them gaining from a cut and losing from a rise, and it is the
  other way round.

Around the year where gains turn into losses, the two versions also differ by a few years of
birth. The direction for GDP, capital and wages was right for every change of one rate that
the page offers. The size was not: a tax on capital of 35% lowered long-run GDP by 2.07% in
that version, and lowers it by 0.96% in this one. A cut in the benefit to 35% was worth 3.26% to
people born in 2040, and is worth 0.99% now.

### The Classroom's Simpler Model

`SimpleOLGModel` (`simple.py`) is an older and simpler model that one classroom assignment
uses. It starts from a GDP of $29 trillion and a capital stock of three times that, saves a
fixed 20% of income, and lets government borrowing displace private capital. The change of
December 2026 did not touch it.

**References**: Diamond (1965); Auerbach and Kotlikoff (1987), *Dynamic Fiscal Policy*;
Auerbach, Gokhale and Kotlikoff (1991).

---

## Spending Proposals

### Budget authority → outlays (spend-out)

A spending proposal states **budget authority**; a budget score reports
**outlays**. `SpendingPolicy` keeps the two distinct and converts between them
with a lagged convolution:

```
outlays_t = Σ_k s_k · BA_{t−k}
```

`s` is a first-year/out-year profile keyed by **account class** — the thing that
governs how fast an obligation becomes a disbursement. Pay and benefits disburse
at once; construction and capital take years.

| Account class | What it covers | s₀ | Σs | 10-yr outlay/authority on a level path |
|---|---|--:|--:|--:|
| `personnel_and_benefits` | pay, allowances, medical-care enrolment | 0.921 | 1.000 | 0.991 |
| `mandatory_benefit` | direct benefit payments, outlaid when owed | 0.977 | 1.000 | 0.998 |
| `operations_and_support` | agency operations, O&M, force structure, across-the-board caps | 0.539 | 0.977 | 0.893 |
| `grants_and_procurement` | project and formula grants, student aid, foreign assistance, procurement, R&D | 0.405 | 1.000 | 0.848 |
| `construction_and_capital` | construction, infrastructure and other capital grants | 0.022 | 0.973 | 0.663 |

**Provenance.** The profiles are fitted by non-negative least squares on the
14 options in CBO, *Options for Reducing the Deficit: 2025 to 2034*
([publication 60557](https://www.cbo.gov/publication/60557)) that publish both a
budget-authority row and an outlays row **and are not scored by the validation
battery**; the five that are scored never donate to any profile, and option 44 is
excluded because its outlays exceed its authority in every year. Class assignment
is a classification from the predominant account type each program funds, never
a fit. OMB Circular A-11 publishes no numeric outlay-rate table (see
[VALIDATION_NOTES.md](VALIDATION_NOTES.md) §5a); CBO's account-level spendout
rates (publications 61913 and 62256) are the open external cross-check.

The window truncates the **tail, not the head**: authority whose outlays fall
past the projection end is dropped — the truncation official 10-year totals
embed — while a policy that began before the window still spends its earlier
authority into it. `immediate` (the identity, `s₀ = 1`) remains available as an
explicit choice and is the default for nothing.

### What a Dollar of Spending Does to Output

The score of a spending proposal leaves the economy as CBO projects it. The view with economic
feedback counts a dollar of purchases as a dollar of demand and a dollar of benefits as 70 cents,
and it takes CBO's response of output to demand, whatever the money buys
([Dynamic Scoring](#dynamic-scoring)). It does not raise the response in a recession.

A `SpendingPolicy` still has the fields `gdp_multiplier` and `employment_per_billion`, and a
`TransferPolicy` has `labor_force_participation_effect`. Only the engine that was removed in
December 2026 read them, so they change nothing. They stay because the fingerprint of a shared
link is made from every field.

---

## Uncertainty Analysis

### Sources of Uncertainty

1. **The baseline.** Incomes, prices and growth will differ from what CBO projects.
2. **How people respond.** The best long-run estimates of the elasticity of taxable income
   run from about 0.12 to 0.40
   ([Saez, Slemrod and Giertz 2012](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf)).
   The calculator uses 0.25 for people in the top tax bracket and 0.03 for everybody else.
3. **The economy.** Models disagree widely about how far a tax or spending change moves
   output (see [Dynamic Scoring](#dynamic-scoring)).
4. **The data.** IRS statistics come out about two years late. The newest here are for tax
   year 2023.

### The Error Range on the Site

The website, the API and the older Streamlit app can show an error range beside a score. It
says how far the calculator has been from published scores of the same kind of policy. The
inner range is that kind's average gap and the outer range its largest, both from the option
checks in [Validation Results](#validation-results).

There is a range only when at least three different designs of that kind, moving the deficit
in the same direction, have been tested with the method the score uses. A rate change also
has to be no larger than the tested ones. Where there is no range, the page says why. The
rule is `band_decision` in `fiscal_model/validation/credibility.py`.

### Low and High Estimates in the Python Library

`ScoringResult.low_estimate` and `high_estimate` are something else. They take a fixed share
of each year's score, and the share grows with time:

```python
share = 0.10 + 0.02 * years_out
share *= policy_factor   # 1.2 for a TaxPolicy, 0.8 for a SpendingPolicy, 1.0 for the rest

low = score - 0.9 * abs(score) * share
high = score + 1.1 * abs(score) * share
```

A package's low and high are the sums of its components'. None of these numbers has a source.
This is not a confidence interval, and it does not use the calculator's record against
published scores. The website does not show it. The older Streamlit app shades it on the
cumulative chart and lists it in the CSV download, and `POST /score/tariff` returns it.

---

## Comparison to Official Methods

### vs. CBO

| Feature | CBO | This Model |
|---------|-----|------------|
| Conventional ten-year estimates | ✅ | ✅ |
| How taxable income responds to tax rates | ✅ | ✅ An elasticity of 0.25 in the top bracket and 0.03 below it |
| Money counted in the fiscal year it arrives in | ✅ | ✅ With one share for each kind of tax ([sources](#when-the-money-arrives)) |
| Dynamic estimates | ✅ For some major bills, with its own models ([CBO 2026](https://www.cbo.gov/system/files/2026-02/61257-KeyMethods.pdf)) | ✅ On request, from responses that CBO has published ([how](#dynamic-scoring)) |
| GDP and employment effects | ✅ | ✅ |
| Revenue feedback | ✅ | ✅ |
| Crowding out | ✅ | ✅ Through interest rates, with CBO's numbers |
| 10-year window | ✅ | ✅ |
| Uncertainty ranges | ✅ | For kinds of policy with at least three tested designs |
| Return-level microsimulation | ✅ ([CBO 2018](https://www.cbo.gov/publication/54096)) | On a Census household file, for "Who pays", tax credits and some of Build's overlaps |

### vs. JCT (Joint Committee on Taxation)

JCT is the official congressional scorer for tax legislation, using IRS SOI microdata with proprietary behavioral models.

| Feature | JCT | This Model |
|---------|-----|------------|
| Return-level microsimulation | ✅ ([JCX-75-15](https://jct.gov/getattachment/0308b4da-ff48-4e9e-92f6-3592eb6a45ac/x-75-15-4776.pdf)) | On a Census household file, for "Who pays", tax credits and some of Build's overlaps |
| Distributional tables | ✅ | ✅ |
| Corporate model | ✅ | ✅ |
| International (GILTI/FDII/Pillar Two) | ✅ | ✅ |
| Public methodology | Partial | ✅ |

### vs. TPC (Tax Policy Center)

| Feature | TPC | This Model |
|---------|-----|------------|
| Microsimulation | ✅ | Census household file, for income tax changes |
| Distributional tables (quintile/decile) | ✅ | ✅ |
| Winners/losers | ✅ | ✅ |
| TCJA component breakdown | ✅ | ✅ |
| Public methodology | ✅ | ✅ |

**The household calculation is tested against six published tables**, three from
the Joint Committee on Taxation and one each from the Tax Policy Center, the
Treasury and the Penn Wharton Budget Model. The average gap is 0.2 share points for
the 2017 law's rates, 1.4 for its child credit, 2.8 for the 2021 payments and credits,
**3.6 for ending the SALT cap**, 0.8 for today's payroll taxes, and **3.4 for a higher
Social Security maximum**. For the SALT cap the calculator gives returns of $1 million
and over 41.1% of the tax cut, and the Joint Committee gives them 52.2%. The full
tables are in
[VALIDATION.md](VALIDATION.md#distributional-validation), and
`python scripts/distribution_tests.py` prints them.

Until 2026-12-23 this section reported seven tables with gaps of 0.00 to 5.65
points. Six of the seven were not what they cited, so those figures are withdrawn
(`ERR-2026-012`).

### vs. Penn Wharton Budget Model (PWBM)

| Feature | PWBM | This Model |
|---------|------|------------|
| Overlapping-generations model | ✅ | ✅ On the Generations page, apart from the scores |
| 30+ year horizon | ✅ | ✅ A 75-year path with 55 age groups |
| Generational accounts | ✅ ([PWBM 2022](https://budgetmodel.wharton.upenn.edu/issues/2022/6/22/w2022-2)) | ✅ |
| Dynamic estimates | ✅ With its overlapping-generations model ([PWBM 2024](https://budgetmodel.wharton.upenn.edu/p/2024-05-22-tcja-extenders/)) | ✅ From responses that CBO has published ([how](#dynamic-scoring)) |
| GDP and employment effects | ✅ | ✅ |
| Crowding out | ✅ | ✅ Through interest rates, with CBO's numbers |

### vs. Yale Budget Lab

| Feature | Yale | This Model |
|---------|------|------------|
| Dynamic estimates | ✅ Runs FRB/US itself ([Yale](https://budgetlab.yale.edu/research/dynamic-scoring-using-frbus-macroeconomic-model)) | ✅ From responses that CBO has published ([how](#dynamic-scoring)) |
| GDP and employment effects | ✅ | ✅ |
| Revenue feedback | ✅ | ✅ |
| Crowding out | Not as a channel of its own in FRB/US ([Yale](https://budgetlab.yale.edu/research/dynamic-scoring-using-frbus-macroeconomic-model)) | ✅ Through interest rates, with CBO's numbers |
| Tax microsimulation | ✅ ([Yale](https://budgetlab.yale.edu/research/tax-microsimulation-budget-lab)) | On a Census household file, for "Who pays", tax credits and some of Build's overlaps |
| Distributional analysis | ✅ | ✅ |
| Capital gains realizations | ✅ An elasticity of 0.62 ([Yale](https://budgetlab.yale.edu/research/behavioral-responses-capital-gains-realizations)) | ✅ 0.72 at a 22% tax rate, plus a first-year response |
| Trade/tariff policy | ✅ | ✅ |
| International tax (Pillar Two) | ✅ ([Yale 2025](https://budgetlab.yale.edu/research/international-tax-age-pillar-2)) | ✅ |
| Public methodology | ✅ | ✅ |

[VALIDATION.md](VALIDATION.md#beside-two-open-source-models) sets the calculator beside the Budget
Lab's Tax-Simulator and a second open-source model on five options.

### Known Limitations

1. **Most income tax scores start from IRS totals** by income class and filing status, and not
   from individual returns. The household file is used for "Who pays", two tax credits and some
   of the overlaps Build measures.
2. **Pass-through business income** is not modeled return by return.
3. **Ten states only**, with simplified state rules and no local income taxes.
4. **Economic feedback is a chain of published responses** and not a model of the whole economy.
   Beside [three estimates by CBO](#beside-three-estimates-by-cbo) it has the right sign every time,
   and its amounts are 39% to 74% off. On most pages it has no change in how much people work.
5. **The alternative minimum tax** is worked out for groups of returns, which gives too little of it.
6. **How much of a tax year arrives in the same fiscal year** is one share for each kind of tax. It is
   the same in every year, except in the first year of a change to the minimum tax.
7. **The newest IRS totals are for tax year 2023.**

---

## Validation Results

Benchmarks fall into **four** epistemically different tiers, plus a separate
distributional number. We report them separately because conflating calibration
with prediction overstates the model's predictive power, and there is **no single
“validated within X%” figure for this model**. Every number below reproduces live
via `python scripts/cold_holdout.py`, `python scripts/run_loo.py` and
`python scripts/run_validation_dashboard.py`; see [`docs/VALIDATION.md`](VALIDATION.md)
for the full matrix.

### Tier 1 — Out-of-sample predictions (uncalibrated, bottom-up from IRS SOI)

No fitting to the official target — the genuine test of predictive accuracy.
Every case is pre-registered in `fiscal_model/validation/preregistered.py`, in a
commit that lands *before* the commit that first scores it.

**45 pre-registered cases, mean absolute error 7.9% (median 5.6%); 40 of 45
within 15%, 42 of 45 within 25%** (`python scripts/cold_holdout.py`). The website calls them
option checks. They are 38 options from four of CBO's *Options for Reducing the Deficit*
volumes (2018, 2020, 2022 and 2024), three Treasury proposals, a surcharge that the House
passed in 2021 and parts of three enacted laws.
The [Audit page](https://fiscal.lwilsesamson.com/audit) lists every case and gives a reason for
every gap of 15% or more. [VALIDATION.md](VALIDATION.md) has the full record.

| Kind of policy | Cases | Average gap | Largest gap |
|----------------|------:|------------:|------------:|
| Spending laws | 3 | 4.2% | 9.8% |
| Discretionary spending changes | 5 | 4.6% | 10.8% |
| Payroll tax changes | 8 | 5.0% | 6.6% |
| Income tax rate changes | 11 | 6.0% | 30.5% |
| Changes to deductions and exclusions | 2 | 7.1% | 12.8% |
| Corporate rate changes | 4 | 8.7% | 13.4% |
| Income surtaxes | 5 | 12.9% | 47.9% |
| Capital gains changes | 7 | 14.1% | 43.9% |

What to know before quoting the average:

- **The 45 cases are 23 different designs**, because CBO prices the same option again in later
  volumes. Averaged by design the error is 10.2%. The four corporate cases are one reform, a
  one-point rise, from four volumes.
- **None of the 45 is a tax cut.**
- **The corporate cases use a factor set from Tax Foundation's and Penn Wharton's estimates**
  ([Corporate Tax](#corporate-tax)). Without it the average is 10.7%, with 36 of 45 within 15%
  and 39 of 45 within 25%.
- **The largest gaps** are the House's 2021 surcharge above $10 million (47.9%), CBO's option to
  tax gains at death (43.9%) and Treasury's 39.6% top rate (30.5%). The next one is 16.8%.
- **The base follows the source's own words.** Changes to ordinary brackets are scored on
  ordinary taxable income, without long-term gains and dividends. Surtaxes are scored on the
  income their source names. The choice is never made to fit.

A custom rate change shows the error range of its kind where enough designs were tested
([Uncertainty Analysis](#uncertainty-analysis)).

#### The years each case is scored on

The tier's default window is FY2025–2034, which is also the window of 17 of the sources.
`CBOScore.scoring_window_first_year` scores a case on other years, and 27 cases use it to match
their source. The last one differs in name only: CBO's table for the repeal of two Social
Security rules begins in 2024 and has nothing in that year (`ssfa_wep_gpo_repeal_outlays`).
`tests/test_comparison_years.py` holds this for every row in all the tiers.

The field moves the scorer's window and the policy's start together, and a test pins that.
Changing it on a case that has already been scored is a supersede and not an edit: a new ledger
entry in one commit, the first scoring in the next, the old row kept and the target unchanged.
Four cases went through it.

- `treasury_capgains_39_plus_stepup_elim.v2` is scored on FY2022–2031, the years of Treasury's
  FY2022 Green Book. The window was worth 28.7 of the 43.3 points the row was off at the time
  ([memo](../planning/memos/FY2022_TARGET_WINDOW.md); `scripts/window_offset_capgains.py` prints
  the breakdown).
- `iija_2021_discretionary.v3` is scored on the same ten years and is 0.3% off. Two larger
  differences nearly cancel in it. The calculator spends 4.5% more in total than CBO does, and
  $19.8B of that falls after the window.
- `illustrative_1pp_all.v3`, one more point on every rate, is scored on FY2023–2032, like the
  option's other alternatives in CBO's volume of December 2022. That took it from 23.4% over, on
  FY2025–2034 and today's law, to 5.6% under. On the incomes CBO projected at the time, which the
  next section is about, it is 7.6% under.
- `fra_2023_discretionary_caps.v3`, the budget caps of 2023, is scored on FY2024–2033 and starts
  from the budget authority that CBO prints for each year, as the infrastructure law does. It is
  2.5% under and tests only how fast money is spent. On those years with the first year's cut
  carried forward at 2% a year (`.v2`) it was 17.5% under, because the law cuts more in 2025
  ([plan](../planning/lanes/REVIEW_comparison_years.md)).

#### The projection each case is scored on

A published figure rests on what CBO projected when it was made. Most cases run on CBO's
projection of February 2024, the one behind the 2024 volume. Cases from older documents take the
part that matters to them from the projection of their own time:

- The three corporate options from the volumes of 2018, 2020 and 2022 take corporate receipts from
  the projections of April 2018, September 2020 and May 2022 (since September 2026).
- The 16 options on income tax rates, surtaxes and payroll taxes in the same volumes take wages,
  incomes and the dollar amounts in the law (since December 28, 2026). So does the House's
  surcharge of 2021, from the projection of July 2021. The Joint Committee on Taxation's estimate
  names none, and its analysis of what the same bill does to the economy counts from that one.

CBO printed its older projections of wages, of the economy and of consumer prices, and the tables of
incomes that went with them are not on file. So a payroll tax reads the older projection's wages. For
an income tax, the income of each year is the one in CBO's 2024 projection, times the growth of the
economy that the older projection had since its last completed year, over the growth that the 2024
projection has since the same year. The brackets and the other amounts in the law move the same way
with prices, and an amount fixed in dollars stays. `fiscal_model/projections_by_date.py` has the
rule, and `scripts/build_projections_by_date.py` makes its table from CBO's files and reports.

Before that, these 17 cases ran on wages and incomes from 2024, after the inflation of 2021 to 2023.
Fourteen of them came closer and three moved away: the House's surcharge (40.9% to 47.9% under), one
more point on every rate in 2022 (5.6% to 7.6% under, and 3.5% since the income comes from [CBO's
brackets](#the-income-above-a-threshold)) and one of CBO's two surtaxes of 2022 (0.6% to 2.0%
under). Their average gap went from 15.3% to 8.6%. It is 6.0% today. Six of the
17 are payroll taxes, and [the rule for what those cost in other
taxes](#what-a-payroll-tax-costs-in-other-taxes) has changed since.

CBO's own tables give a check on the rule that uses nothing of this calculator. Before anybody
responds, one more point on every rate raises 1% of ordinary taxable income. CBO's published score
of its 2024 option is 12.4% below that amount. On the incomes of 2024 the scores of its 2022 and 2020
options were 14.8% and 25.1% below it. On the incomes of their own projections they are 12.9% and
13.1% below (`scripts/ordinary_base_decomposition.py`).

The three options on capital gains and the one on employer health coverage in the older volumes
still run on 2024's amounts, because CBO's older projections of gains and premiums are not on file
([plan](../planning/lanes/REVIEW_older_projections.md)).

#### How this tier changed

| 2026 | What changed | Cases | Average gap |
|------|--------------|------:|------------:|
| Sep 1 | Options from CBO's 2024 volume join the first few cases (PR #72) | 23 | 43.4% |
| Sep 1 | Parts of three enacted laws join, one case is withdrawn and one target corrected (#74, #75) | 25 | 52.6% |
| Sep 2 | Spending is paid out over several years, and the 2021 infrastructure law follows CBO's own schedule (#85, #88) | 25 | 34.4% |
| Sep 2 | Capital gains get a new base, a new response and a new estimate of gains at death (#95) | 25 | 31.3% |
| Sep 2 | CBO's option to tax employer health premiums joins (#100) | 26 | 31.0% |
| Sep 5 | The tax on gains at death leaves out what no such proposal taxes, one option is indexed and one target corrected (#105, #107, #108) | 26 | 18.0% |
| Sep 5 | New bases for the payroll, corporate and capital gains taxes (#113, #114, #116) | 26 | 15.9% |
| Sep 5 | The corporate base follows CBO's receipts (#121) | 26 | 15.2% |
| Sep 6 | Thresholds by filing status, estates by size, and one Treasury row on its own years (#126, #127, #132) | 26 | 15.0% |
| Sep 10 | Incomes grow to each year, and adjusted gross income is used where the source names it (#144, #146) | 26 | 14.7% |
| Sep 11 | A new count of the people who die each year (#151) | 26 | 14.5% |
| Sep 11 | The infrastructure law on its own ten years (#160) | 26 | 13.8% |
| Sep 11 | Four cases withdrawn because no document prints their target, and one target replaced (#162) | 22 | 11.3% |
| Sep 11 | The baseline reads CBO's own tables (#159) | 22 | 11.6% |
| Sep 11 | Tax brackets by year (#165) | 22 | 11.8% |
| Sep 11 | 22 options from CBO's 2018, 2020 and 2022 volumes join (#169) | 44 | 18.0% |
| Sep 13 | The older corporate options use the forecasts of their own years (#173) | 44 | 15.2% |
| Nov 5 | Incomes grow along CBO's own income path (#246) | 44 | 15.1% |
| Nov 17 | The corporate factor (#260) | 44 | 12.2% |
| Nov 25 | The response to a rate change depends on the bracket (#283) | 44 | 10.6% |
| Nov 26 | A capital gains rate change reaches only the brackets it names (#292) | 44 | 10.5% |
| Dec 22 | People and income above a threshold are counted separately, and Treasury's 39.6% top rate is scored on the law Treasury used (#397) | 44 | 11.5% |
| Dec 27 | Gains inside a surtax respond as on the capital gains pages, a surtax's threshold follows its source, and the House's 2021 surcharge joins (#434) | 45 | 12.7% |
| Dec 27 | Income-tax money counts in the fiscal year it arrives in, most people respond less to a rate change, the minimum tax takes its part back, and sales made a year early are taxed (#452) | 45 | 12.5% |
| Dec 28 | Two cases move to the years of their own figure, and the budget caps start from CBO's amount for each year (#454) | 45 | 11.8% |
| Dec 28 | 16 options from CBO's 2018, 2020 and 2022 volumes and the House's 2021 surcharge take the wages and incomes CBO projected at the time (#455) | 45 | 9.3% |
| Dec 28 | What a payroll tax costs in other taxes comes from the tax rates of the people who pay it, and employers owe half of four Medicare options (#456) | 45 | 8.3% |
| Dec 28 | The income that a change of rates falls on comes from CBO's own tax brackets (#458) | 45 | 7.9% |

Part of this is which cases are counted. The step from 26 cases to 22 changed targets and not one
score, and the step to 44 raised the average because the new cases were harder. Several steps
made single cases worse. [VALIDATION.md](VALIDATION.md) tells each step in full, those included.

### Tier 2a — Calibrated reference models (fitted; no test of the calculator)

Rows whose amount is one a document prints for the policy, or one that was typed in or set
by hand to reach an existing figure for it. Useful as auditable, source-linked
reconstructions of official scores, *not* as independent confirmation. **12 fitted
benchmarks, mean absolute error 10.5%, 9 of 12 within 15%** (2026-12-28). Four of the 12 are
compared with a figure no document prints, and the other 8 read 13.3%.

- **One carries published amounts**: CBO's estimate of the investment tax on active owners'
  profits.
- **Five use an amount set for the figure they are compared with**: the 2021 child credit on
  2021 law, repeal of each AMT, the $50,000 employer-health cap and the end of step-up with a
  $1 million exemption.
- **Six use an amount set from an existing figure for the policy**: the enhanced premium
  credits, the $50 carbon tax, repeal of the clean-energy credits, the 28% charitable limit,
  and two foreign-income proposals of the 2025 budget. They came back from Tier 2b on
  2026-12-24 ([lane record](../planning/lanes/REVIEW_older_figures.md)). For all but the
  premium credits and the charitable limit that figure has since been replaced, so the gap
  is mostly the distance between two outside figures.

Ten rows left this tier on December 28, 2026, when [the 2017 law](#tcja-extension) began to be
worked out on tax returns: the full extension, the extension without the SALT cap, the tax rates
alone, the estate exemption and six of JCT's rows for the July 2025 law. Their gaps had been small
by construction, so the average of the rest is higher than the 8.5% that all 22 had.

The paragraphs below describe earlier states
of the tier. (Earlier
revisions of this file quoted “≈ 5% across 29 benchmarks”, then 2.7% over 34,
then 2.8% over 33, then 2.2% over 30, then 1.6% over 23;
`scripts/cold_holdout.py` is now the only place this figure should be read from.)

**Quote the count with the rows that left it — by September 2026 there were four
different reasons, and the first was a mistake.** `ScorecardSummary.revised_target_entries`
was **16** when this was written and is 32 today: those
calibrated targets have been corrected through the Tier-2 revision ledger
(`fiscal_model/validation/target_revisions.py`), and a constant fitted to a
superseded figure was read as not fitted to its replacement, so the revised rows moved
to Tier 2b by themselves. The constant was still an amount set to reach a figure for the
policy, and since 2026-12-24 only an amount that is worked out moves a row. **Wave 4's
provenance pass took this tier 28 → 23** on exactly that rule, moving
`biden_eitc_childless`, `eliminate_salt`, `extend_enhanced_ptc`,
`ira_enforcement` and `repeal_salt_cap` out mechanically; retuning any of them to
close the new gap would have been the relaxation, and none was touched. Held in
place instead, this tier reads **28 benchmarks at 3.0%, 27 of 28 within 15%**
(the one miss being `eliminate_salt` at 22.3%), or 29 at 5.2% with the revised
TCJA-AMT row held in too — the n=29 reading earlier revisions quoted as 4.3%.
Second, **Wave 2 took
this tier 33 → 30**: deleting `fiscal_model/validation/scenarios.py`'s per-case behavioral
tuples removed the only constants ever fitted to the three capital-gains
scenarios, so they now report in Tier 2b too. Third, **Wave 3's L8 lane took it
30 → 28**: `universal_coverage_rate` became a Census measurement and
`china_effective_coverage` was deleted for an incremental-rate identity, so the
two Trump tariff rows — which had been reading 1.1% and 6.2% off constants
fitted to them — now report in Tier 2b at 42.0% and 44.3%. **Fourth — and this
one is not the ledger's — PR #119's offset-sign sweep took it 23 → 21**:
`trump_corporate_15` and `repeal_ptc` were reclassified `calibrated_to_target=False`
because each annual had been fitted so that *static × (1 + offset share)* landed on
its target, and signing the offset took the score to *static × (1 − offset share)* —
a movement of twice the offset. **A constant that reproduced its target only
through a defect is not a calibration to that target**; neither was retuned and
neither got a readiness exemption. Held in place, this tier reads **23 at 7.7%,
21 of 23 within 15%** (the sweep's own lane doc records 3.4%, which was true before
PR #122 moved `trump_corporate_15`'s target off the model's own output and that row
went 22.3% → 121.6%), 28 at 8.0% with Wave 4's five also held in, and 29 at 10.0%
with the TCJA-AMT row on top. The mean *fell*
2.8% → 2.2% → 2.0% → **1.6%** and then rose to **1.7%**, and the worst row is still
`tcja_no_salt_cap` at 13.9%: every row that left on the first three mechanisms was
one this tier had been carrying, and the two that left on the fourth were below the
mean only by virtue of the bug. Composition, not accuracy.

| Policy | Official Score | Model Score | Error | Status |
|--------|----------------|-------------|-------|--------|
| **2017 law, full extension** | **$3,423B** | **$2,887B** | **15.7%** | reconstruction on tax returns since 2026-12-28 (carried published amounts before) |
| **Corporate rate to 28%, on today's law** | **−$1,410B** | **−$959B** | **32.0%** | reconstruction from CBO's receipts |
| **Corporate rate to 15%, on today's law** | **$1,105B** | **$932B** | **15.6%** | reconstruction from CBO's receipts |
| **The 2025 law's write-off of equipment** | **$363B** | **$487B** | **34.4%** | reconstruction from what businesses buy |
| **2021 child credit, on 2021 law** | **$1,600B** | **$1,600B** | **0.0%** | calibrated (no page uses it) |
| **2021 child credit, on today's law** | **$553B** | **$536B** | **3.1%** | reconstruction, family by family |
| **The American Family Act's monthly child credit** | **$1,354B** | **$1,463B** | **8.1%** | reconstruction, family by family |
| **The Keep Your Pay Act** | **$6,713B** | **$5,907B** | **12.0%** | reconstruction, tax returns and families |
| **Estate: the 2021 bill** | **−$430B** | **−$331B** | **22.9%** | reconstruction from CBO's receipts since 2026-12-23 (was −$450B, 0.0%) |
| **Repeal individual AMT, on today's law** | **$271B** | **$75B** | **72.5%** | reconstruction from CBO's projection |
| **SS Donut Hole $250K** | **−$1,427B** | **−$1,563B** | **9.5%** | reconstruction from the pay above the maximum in CBO's projection (was −$2,700B, 89.2%) |
| **Eliminate SS Cap** | **−$1,893B** | **−$2,091B** | **10.4%** | reconstruction from the pay above the maximum in CBO's projection (was −$3,200B, 0.0%) |
| **SS Cap to 90%** | **−$728B** | **−$955B** | **31.3%** | reconstruction from the pay above the maximum in CBO's projection (was −$800B, 0.0%) |
| **Repeal Corporate AMT** | **$220B** | **$227B** | **3.0%** | calibrated, on its figure's own FY2022–2031 since 2026-12-28 |
| **Limit the employer health exclusion** | **−$826B** | **−$656B** | **20.6%** | reconstruction from JCT's cost of the exclusion |
| **Tax gains at death, no exemption** | **−$758B** | **−$341B** | **55.0%** | reconstruction from the wealth of people who die |
| **2021 credit for workers without children, on today's law** | **$143B** | **$135B** | **5.6%** | reconstruction, family by family |
| **Investment tax on active owners' profits** | **−$342B** | **−$342B** | **0.0%** | carries CBO's yearly estimate |
| **Carbon tax, $50 a ton** | **−$1,877B** | **−$1,715B** | **8.6%** | calibrated: one factor was set by hand to reach an older −$1,700B |
| Cap employer health at $50,000 | −$450B | −$450B | 0.1% | calibrated (no page uses it) |
| **Repeal the SALT cap, on today's law** | **$916B** | **$1,279B** | **39.5%** | reconstruction from who would itemize |
| Repeal the SALT cap, on a permanent $10,000 cap | $1,169B | $1,148B | 1.8% | reconstruction from who would itemize (was $806B, 31.0%, on 2023's itemizers) |
| 2017 child credit, extended | $693B | $645B | 6.9% | reconstruction, family by family (was $600B on a typed-in amount) |
| Extend the 2017 law's AMT relief | $1,357B | $669B | 50.7% | reconstruction (was $451B, 66.8%, on a typed-in amount) |
| Eliminate mortgage deduction | −$368B | −$245B | 33.4% | reconstruction (was −$257B, 30.2%, on a typed-in amount) |
| 2017 law, extended without the SALT cap | $5,100B | $4,700B | 7.8% | reconstruction on tax returns (carried published amounts before) |
| 2017 law, tax rates only | $2,159B | $1,942B | 10.0% | reconstruction on tax returns (carried published amounts before) |

*Positive values indicate deficit increase (cost); negative values indicate deficit reduction (savings). All estimates are 10-year totals.*

*Rows this table used to carry that no longer belong in it:* the two Trump
tariff rows left in Wave 3 when L8 replaced their fitted coverage constants with
Census measurements, and report in Tier 2b at **42.0%** and 44.3%; the two PWBM
capital-gains scenarios left in Wave 2 with the constants fitted to them and now
report in Tier 2b at +167.5% and −144.2%, on the IRS's gains since 2026-12-28; Biden GILTI reform, FDII repeal and IRA
drug negotiation left earlier, in the Phase E provenance pass, and report in
Tier 2b at **38.4%**, **29.9%** and **93.3%**; and **five more left in Wave 4**
(`biden_eitc_childless` 9.5%, `eliminate_salt` 22.3%, `extend_enhanced_ptc`
9.3%, `ira_enforcement` 4.7%, `repeal_salt_cap` 1.2%) when PR #107 moved their
targets, so a constant fitted to a superseded figure is no longer fitted to what
the row is scored against; and **two more left in PR #119** — `trump_corporate_15`
(now 121.6% against a published range) and `repeal_ptc` (18.5%) — when the
offset-sign sweep showed each annual had been fitted so that
*static × (1 + offset share)* hit its target, which is not a calibration to that
target at all. Since 2026-12-24 a moved target takes no row out, and `extend_enhanced_ptc`
and the GILTI reform are back. `scripts/cold_holdout.py` prints the live
membership of both tiers and is the only place it should be read from.

### Tier 2b — Unfitted module reconstructions (target never fitted to)

**71 policies, mean absolute error 28.4%, median 20.6%; 29 of 71 within 15%, 41 of
71 within 25%** (2026-12-28; with the three withdrawn comparisons held in at the error they
carried, 74 at 38.3%). Two of the 71 rows have a figure no document prints, and the other 69
read 28.6%.

**The average fell from 31.0% to 28.3% because ten rows joined.** The 61 rows that were here before
did not move. The ten are on the 2017 and 2025 tax laws, and they averaged 11.6%
([plan](../planning/lanes/REVIEW_law_of_2017_from_returns.md)). Later the same day it rose to 28.4%,
when the [household file](#the-household-file) was matched to the returns that have children.
Eighteen comparisons moved. Seven came closer to their figures and eleven went further away. The
one that moved most is Treasury's estimate of a larger credit for workers without children, from
11.8% to 17.9% under it ([plan](../planning/lanes/REVIEW_children_on_returns.md)).

**Three rows miss by more than their whole figure**, and without them the average is 23.4%: Penn
Wharton's two scores of a 39.6% rate on capital gains (167.5% and 144.2%) and a 4% tax on stock
buybacks (115.6%).

On December 28, 2026, four rows moved with the rule for [what a payroll tax costs in other
taxes](#what-a-payroll-tax-costs-in-other-taxes), and the average went from 31.0% to 30.5%. Ending
the Social Security maximum went from 10.9% over to 3.3% under, the tax above \$250,000 from 17.1%
over to 2.1% under, and new state and local workers from 16.5% to 0.9% under. The maximum at 90% of
earnings went the other way, from 10.5% to 16.5% over. Then the tax above the maximum was counted when
it is paid ([plan](../planning/lanes/REVIEW_payroll_arrival.md)), which took the three to 6.1% under,
5.9% under and 13.0% over and left the average where it was. Next, [the income above a
threshold](#the-income-above-a-threshold) came from CBO's own tax brackets. That moved one of these
rows, the Keep Your Pay Act, from 10.6% to 12.1% under, and the average to 30.6%. Last, [the pay above
the Social Security maximum](#changes-to-the-taxable-maximum-and-a-tax-above-a-threshold) came from
CBO's own share of earnings below it. That took the three to 10.4% over, 9.5% over and 31.3% over and
the average to 31.0%. All three are further from CBO than before, as the plan had said.

Earlier that day the rows moved to the ten years of their published figure
([plan](../planning/lanes/REVIEW_comparison_years.md)), which took the average from 27.1% over 62 to
31.0% over 61.
Penn Wharton's two rows, which had been 43.4% and 74.6% under, also gave up a typed-in $100 billion
a year of gains for the IRS's amounts, and they are most of the rise. Treasury's 28% corporate rate
of 2021 went from 11.4% over to 23.8% under, on the receipts CBO expected in February 2021. The 2017
child credit went from 1.1% over to 9.6% under, the 2017 law's AMT relief from 42.8% to 50.7% under
and the insulin cap for everybody from 39.0% to 46.6% under. One row left, because it was the same
option of CBO's as an option check.

The [household file](#the-household-file) was made anew before that. Eleven rows moved and
the average did not. The childless EITC in the Treasury's 2024 design went from 1.1% to 11.8% under
its figure and the 2017 child credit from 9.3% to 1.1% over. The other nine gaps changed by about
three points or less.

The average was 26.8% until income-tax money counted in the fiscal year it arrives in
([When the Money Arrives](#when-the-money-arrives)). Fourteen rows moved. Three came closer by
more than five points: the childless EITC (8.7% to 1.1%), the 2017 child credit (15.4% to 9.3%)
and the end of the SALT deduction (6.8% to 1.3%). Four moved away by about as much or more: Penn
Wharton's capital gains rate with today's step-up (28.4% to 43.4%), the tax on gains at death with
no exemption (48.3% to 55.0%) and the two rows on the 2017 law's AMT relief (37.0% to 42.8% and
49.0% to 54.0%).

Seven rows for proposals before Congress had joined earlier that day, with the gaps they had then.
The Budget Lab at Yale's
surtax, 47.9% under its figure, took the tier from 25.3% over 55 to 25.7%. The two parts of the
Working Americans' Tax Cut Act came next: its limit on what people owe, 6.0% under Tax
Foundation's figure, and its surtax, 47.8% under. The American Family Act's child credit, 9.0%
over the Tax Policy Center's, was the fourth, and the Keep Your Pay Act, 8.9% under Tax
Foundation's, the fifth. The sixth checks the page on bonus depreciation: the 2025 law's
write-off of equipment, 34.4% over the Joint Committee's score. The seventh is a 4% tax on stock
buybacks, 115.6% over that committee's figure. It is the largest gap in the tier, and by itself it
took the average from 25.4% to 26.8%. The tier read 28.7% over 50 until the tariffs were
scored with CBO's method. On the same
50 rows that took it to 26.0%, and five new rows on the tariffs in force did the rest. The April
2025 tariffs moved the other way, from 10.3% to 54.0% over their published figure. The tier had
read 29.9% over 50 until December 26, when the four SALT rows were worked out from who would
itemize, and 29.4% over 48 until earlier that day, when the drug method was compared with two
CBO estimates for the first time: 3.7% under for the 2022 law's negotiation program and
80.1% under for an insulin cap in private insurance. On December 24 it had fallen from 51 at
33.6%, and three things made most of the difference:

- **One comparison figure.** The steel and aluminum tariff had been set beside $60B, which no
  document prints. Tax Foundation's $123.9B took that row from 258.1% to 73.4% with no change
  in the calculator, and the average down by 3.6 points.
- **IRS money**, which is now scored with CBO's published method. About 1.4 points.
- **Twelve rows that were not tests**
  ([lane record](../planning/lanes/REVIEW_older_figures.md)). The amount behind each had been
  set from an existing figure for the policy. Six are worked out now and stayed, and most of
  their gaps grew. The other six went to Tier 2a. The average rose by 1.2 points.

Seven rows for parts of the 2017 tax law had left on December 23, because the calculator carried
published amounts for them until December 28. They are tests again. With the other six put back at
the error they last had as tests, the tier reads 77 at 27.7%. The paragraphs below describe earlier states of the tier, when
it held 34 rows at 57.9%. **Wave 7's PR #131 moved this tier on accuracy and not on
composition** — the same 34 rows sit in it either side, so 57.6% → 57.9% is
like-for-like and the whole 0.33pp is `repeal_ptc` going **18.5% → 29.6%** when
its fitted $83.0B/yr was replaced by CBO and JCT publication 51298 Table 2's own
annual credit path net of publication 60437's published 19.28% offsetting share.
*Wave D's PR #155 then replaced that single aggregate ratio with a four-channel
composition priced per coverage person-year, taking the window share to
**12.32%** and the row to **23.6%**; the aggregate had been booking CBO's +$21B
of Medicaid and CHIP as a cost rather than a saving, worth $31.39B in the wrong
direction.*
It is a registered regression, and the within-25 count fell 13 → 12 with it.
Everything before that moved on population, in Wave 4 and again in PRs #119 and
#122, so the constant-population comparisons belong beside them: on
the **33 rows the tier held before PR #122** it reads **57.4% / 29.9%**, on the
**31 it held before PR #119** **56.6% / 29.9%** — exactly what it read after
Wave 5 — and on the **26 rows it already held before Wave 4** **65.7% / 40.5%**,
against 61.8% / 38.0% before that. The whole of the 56.6% → 57.4% step is
`trump_corporate_15` going 22.3% → **121.6%** when PR #122 stopped scoring it
against this model's own output and gave it the published PWBM/Tax Foundation
range; the remaining 0.2pp to 57.6% is the new FY2022 corporate benchmark arriving
at 62.9%. **The rise is the honest direction**: this is the tier a row goes to when
nothing is fitted to it, and a row that stops being measured against the model's
own output should be expected to look worse. These are six
populations and must never be read as one number:

- **Fifteen sectoral presets** (international, trade, pharma, IRS
  enforcement, climate) at **82.6% mean / 39.0% median** — twelve of them Phase
  E's, the two tariff rows L8 unfitted, and `ira_enforcement`, which arrived in
  Wave 4 when its target moved; **88.2%** on the constant 14-row population,
  because Wave 4's pharma rebuild moved two rows *away* from their targets
  (expanded negotiation 25.7% → **93.3%**, international reference pricing
  646.2% → **701.0%**) while Wave 4's provenance pass moved seven targets onto
  their documents. The pharma move is a finding rather than a regression, and the
  lane says why: its own negotiation ladder condemned an unsourced $220B Part D
  gross-spending constant that the reference-pricing leg also reads — current
  law's 160 cumulative selections carry $256.8B of gross Part D spending by 2034,
  and CMS's own sentence puts the total at $281B. Keeping the unsourced number
  because it flattered the prediction is what the pre-registration protocol
  exists to stop. They ship in the app
  with an official figure attached and no module constant was ever fitted to any
  of them. Two — the universal insulin cap and international reference pricing —
  diagnosed real federal-incidence bugs in `pharma.py`, and **Wave 1's L7 lane
  repaired both**, taking this subset from 394.1% to 113.8% without fitting a
  parameter to any of the three pharma targets. The insulin *target* was then
  corrected too: CBO publication 57957 scores a private-market insulin cap at
  about **+$11.4B**, i.e. as *adding* to the deficit, against the carried −$15B,
  and the model scores **+$7.0B** — so the row moved from 146.4% with the
  directions disagreeing to **39.0%** with them agreeing, taking this subset to
  104.8% / 40.0%. Reference pricing at −$746B against a −$100B `model_estimate`
  target is the family's largest remaining row; CBO scored H.R. 3's narrower
  international-reference cap at about $456B, which is where a broader policy
  should sit. **Wave 3 then moved two families and neither move was a
  calibration.** L8 took the tariff scores gross → net and the five trade rows
  from a summed 360.8 points of error to **191.9** (auto 152.3% → 82.2%, steel
  73.2% → 11.9%, reciprocal 128.0% → 16.4%, and the two formerly-fitted rows to
  37.1% and 44.3%). L9 gave FDII repeal the base × rate identity the module's
  own rate branch already used, on Treasury OTA's published $130,230M cost, and
  the row went **15.0% → 44.7%** while the package went **41.0% → 49.5%** — both
  pre-registered as regressions before the lane opened a file, because the
  identity moves toward the document and away from a target 54% above it. **Wave
  4's provenance pass then moved seven of this subset's targets onto their
  documents and no model figure at all**: FDII repeal 44.7% → **29.9%** (the
  target came *toward* the model), GILTI reform 17.8% → **38.4%**, the package
  49.5% → **44.1%**, the universal tariff 37.1% → **42.0%**, the auto tariff
  82.2% → **52.8%**, reciprocal tariffs 16.4% → **6.9%** against an in-range
  anchor, and EV credits 14.2% → **25.3%**. Six of the thirteen Wave 4 revisions
  made their row worse, which is the shape a correct provenance pass has.
  **Wave C's PR #150 then moved the five trade rows on the *score* rather than
  the target, and the family got worse by design**: retaliation left the
  conventional figure, where it was a category error against five conventional
  benchmarks, and `Trade` went **34.2% → 43.6%** — universal 42.0% → **36.9%**,
  China 57.2% → **49.1%**, auto 52.8% → **47.2%**, reciprocal 6.9% → **9.5%**
  (and *inside* its published range, distance $3.2B → $0.0B), steel 11.9% →
  **75.3%** on a base that now reaches the Section 232 derivative chapter. On the
  four rows that have a document the family improves **39.7% → 35.7%**; the fifth
  has no document and carries the whole of the net.
- **Eight Phase D P.L. 119-21 line items** (JCT JCX-35-25, transcribed with page
  references to `fiscal_model/data_files/validation/pl119_21_jct_line_items.csv`)
  at **35.8% mean**, 2 of 8 within 15%, scored over JCT's own FY2025–2034 window.
  This is the sharpest available evidence that the calibrated tier is
  reconstruction rather than structure: the TCJA module reproduces CBO's $4.6T
  aggregate to **0.4%** and JCT's own component rows to **36%**, because one
  calibration factor is fitted to the aggregate and no factor is fitted to any
  component. *From 2026-12-23 to 2026-12-28 the module carried the published amounts
  instead, and six of the eight rows reported in Tier 2a. They are worked out on tax returns now
  and are back here. All eight, with the write-off of equipment beside them, are in
  [VALIDATION.md](VALIDATION.md).*
- **Three capital-gains scenarios** at **39.6% mean** — CBO +2pp −14.0%, PWBM
  39.6% with step-up −28.4%, PWBM 39.6% without step-up +76.5%. They arrived in
  Wave 2, when `fiscal_model/validation/scenarios.py`'s per-case behavioral tuples were
  deleted: those tuples *were* the fit, so once they were gone
  `calibrated_to_target` became simply `False`. Because no per-case constant is
  left, these three figures are **identical** to the same three rows in Tier 2c,
  and `run_loo.py --donor-matrix` prints three identical rows — there is nothing
  to hold out.
- **One revised-target row**, `extend_tcja_amt`, at **66.8%**. Its target moved
  from $450B to CRS R48286's published $1,357.1B and the AMT constant — still
  fitted to the superseded figure — was deliberately not retuned, so it reports
  here rather than in Tier 2a. The module's *derived* path scored $855.3B,
  **−37.0%** against the same row.
- **Five Wave 4 provenance arrivals** at **9.4% mean** — `repeal_salt_cap`
  1.2%, `ira_enforcement` 4.7%, `extend_enhanced_ptc` 9.3%,
  `biden_eitc_childless` 9.5%, `eliminate_salt` 22.3%. They left Tier 2a
  mechanically when PR #107 moved their targets, none was retuned, and they are
  the best-scoring population in this tier — which is the whole reason the pooled
  mean fell while the model did not improve.

- **Three corporate/PTC arrivals** at **67.7% mean** — `trump_corporate_15`
  121.6%, `biden_corporate_28_fy2022` 62.9%, `repeal_ptc` 18.5%. The
  worst-scoring population here, and every bit of it is a *target* moving rather
  than a model moving: two came in from PR #119 when signing the behavioral offset
  showed their constants had been compensating for a defect, and the largest moved
  again in PR #122 when its target stopped being this repository's own output and
  became PWBM's and Tax Foundation's published range. The third is a benchmark that
  did not exist before PR #122: Treasury's **FY2022** Green Book row, the only
  rate-only corporate row any Green Book prints, registered as a second published
  target the corporate module is **not fitted to and never will be**.

Nothing in any of the five Wave 4 arrivals was retuned to close a gap, nothing in
the three corporate/PTC arrivals was either, and every row carries a
`known_limitations` note naming the structural cause.

### Tier 2c — Calibrated modules, held out (leave-one-out)

`python scripts/run_loo.py` takes a row's typed-in amount away and asks the module's own
method to rebuild the score. **18 derivable cases, mean absolute error 41.7%, median 22.6%,
6 of 18 within 15%** (2026-12-28), plus **11 cases declared not cross-validatable**. In three
of the eleven the score restates a published figure. In seven nothing was ever fitted, so there
is nothing to hold out. The last one was withdrawn, because an option check makes the same
comparison. All eleven are reported and never folded into the aggregate. Penn Wharton's two
capital gains cases are most of the average. Without them it is 27.5% over 16.

**Only four of the 18 still have an amount to take away**, and they average **57.5%**: repeal
of the individual AMT, the 2021 child credit on 2021 law, the $50,000 employer-health cap and
the 28% charitable limit. The other 14 are worked out the same way in Tier 2b, so their errors
here repeat the ones there. The 2017 estate exemption was the fifth until 2026-12-28, when its
page began to use the same receipts method as the rest of the estate tax.

| Module | Kind | n | Not x-val | LOO mean abs error |
|---|---|--:|--:|--:|
| Payroll | structural (nothing fitted) | 3 | 1 | 17.1% |
| Estate | structural | 3 | 0 | 15.5% |
| Credits | structural (CPS ASEC per-unit) | 3 | 3 | 14.4% |
| Expenditures | bottom-up | 5 | 4 | 31.3% |
| CapitalGains | structural | 2 | 1 | 155.8% |
| AMT | structural | 2 | 2 | 71.1% |

Credits read 17.3% until 2026-12-24, when the child credit extension's target moved, and 11.4%
until 2026-12-27. That day income-tax money began to count in the fiscal year it arrives in, and
the capital gains and AMT averages moved for the same reason (39.6% and 73.9% before). On
December 28 the three moved to the years of their figures, from 8.0%, 45.0% and 67.2%. Payroll
read 12.8% until later that day. Its [offset](#what-a-payroll-tax-costs-in-other-taxes) took it to
7.3%, the month in which the tax is paid to 8.3%, and the pay above the maximum in CBO's projection to
17.1%. Estate read 14.4% until the 2017 exemption moved to the receipts method the same day.
Credits read 14.3% until the household file was matched to the returns that have children. Two of
the three came closer, and the credit for workers without children went further away.

Compare against the 10.5% in Tier 2a: that number measures bookkeeping, this one
measures whether the machinery predicts.

**Wave 7 moved this suite 29.6% → 30.1%, and it is the first move here that is a
derivation rather than a target — registered in advance as a regression.**
PR #128 gave `TaxExpenditurePolicy` a per-reform offset `direction` read off nine
published sources, and the one scored reform whose direction flipped is the
mortgage-interest deduction, on Poterba & Sinai's own $72.4B-without-behavior
against $61.9B-with. `eliminate_mortgage`'s held-out score went −$315.3B
(**−5.1%**) → −$257.9B (**+14.0%**), taking `Expenditures` **35.7% → 37.5%**;
the median stayed at 19.1% and within-15 at 8/18. **The old −5.1% was two errors
canceling**: the held-out annual is JCT's $25.0B against the fitted $26.2B, a
static path 4.5% *low*, and magnifying it by 10% put the score 5.1% *high*.
Signing it correctly gives the base error *plus* the offset instead of *netted
against* it — the same shape as Wave 1's Fiscal Responsibility Act spend-out
finding, where a flattering number turned out never to have been evidence. The
leakage guard is untouched, `eliminate_step_up` is still excluded by it, and no
donor-matrix entry moved.

**Wave 4 moved this suite 28.4% → 29.6% without a single derivation moving.**
`run_loo.py --donor-matrix` differs from pre-Wave-4 main in exactly five lines,
and every derived figure in them is identical: PR #107 moved three of the targets
the suite scores against. `biden_eitc_childless` −38.0% → **−32.1%** (derivation
unchanged at 110.4), `repeal_salt_cap` −29.4% → **−33.5%** (777.0),
`eliminate_salt` +10.2% → **+33.5%** (−1,077.9). Per module that is `Credits`
20.5% → **18.5%** and `Expenditures` 30.2% → **35.7%**; the other four are
untouched, no donor-matrix entry moved, and the leakage guard neither fired nor
was touched. **The mean rose while the model was unchanged, in the same wave
that the reconstruction mean fell while the model got worse — read both with
their populations attached.**

**Wave 3 moved two of the six modules, in opposite directions.** `Credits`
**45.1% → 20.5%**: lane L3 replaced `Δcredit × units × participation` with two
statutory parameter sets run through `MicroTaxCalculator` over CPS ASEC tax units
and differenced on final liability, which prices refundability, the tax limit on
the non-refundable leg and the qualifying-age expansions the identity had
nowhere to put. The single largest correction inside it is a **counterfactual**,
not a parameter: IRC §24's $2,000 reverts to $1,000 after 2025, so a window
opening in 2025 is scored against current law for one year and the pre-TCJA
regime for nine — $883B against a fixed baseline, **$1,528B** against the one the
statute specifies. `Expenditures` **28.8% (n=4) → 30.2% (n=5)**, and the rise is
the better state: PR #100 replaced `annual_cost_no_cap = 120.0` — exactly the
carried $1,200B target over ten — with **$89.55B** computed from IRS SOI Table
2.1 at the statutory schedule, `loo.py`'s untouched leakage guard stopped firing,
`eliminate_salt` re-entered at **+10.2%**, and `repeal_salt_cap` moved
**+4.0% → −29.4%** because its old +4.0% was `−(120.0 − 25.0)`, the same leaked
constant under a different benchmark. Held to the 17 cases the suite carried
before the readmission the mean is **29.5%**; the printed 28.4% over 18 is the
honest figure and the difference is composition.

**Wave 2 had moved three of the six, and one case had left the denominator.**
`CapitalGains` **171.2% → 39.6%** on one frozen literature elasticity set
replacing three hand-set tuples; `Estate` **25.8% → 10.4%** on a SOI-fitted
Pareto size distribution replacing a blend that was exactly invariant in the
exemption; `Expenditures` **39.4% → 28.8%** on declared cap units and SOI
benefit distributions, with `eliminate_salt` excluded for the leakage Wave 3
then closed.

**Before Wave 2 this aggregate had moved twice, and neither move was a model
change.** Wave 1
took it 59.3% → 61.7%, entirely on AMT (79.6% → 100.5%), and that rise was the
module becoming more structural rather than less accurate: L5 replaced a flat
steady-state identity (~$73B/yr) with TPC T25-0049's published year-indexed path.
The plan's hypothesis had been that a missing 2026 phase-in biased the derivation
high; the table shows a **cliff** (0.2M AMT payers in 2025, 7.6M in 2026)
followed by *growth* ($71.6B in 2026 to $124.2B in 2035), so the flat level was
the window's early-year value and indexing it by year **raises** the score. Both
rows therefore moved away from their carried $450B targets. Correcting
`extend_tcja_amt`'s target to the published $1,357.1B then took the aggregate to
58.7% and AMT to **73.9%**: the held-out derivation is **unchanged at $855.3B**
and only the figure it is measured against moved, so that row reads **−37.0%**
instead of +90.1%. Wave 2's 58.7% → **32.3%** is the first move that *is* the
model, with the case-count caveat above attached, Wave 3's 32.3% → **28.4%**
is one model change and one provenance fix pulling against each other, and Wave
4's 28.4% → **29.6%** is provenance alone. See
[VALIDATION_NOTES.md](VALIDATION_NOTES.md) §6.

### Reading the tiers

**Report these separately and never collapse them:**

| Tier | What it measures | n | Mean | Median |
|---|---|--:|--:|--:|
| 1 — out-of-sample, pre-registered | prediction | 45 | **7.9%** | 5.6% |
| 2a — calibrated, fitted | bookkeeping: published amounts, or amounts set from an existing figure | 12 | **10.5%** | 4.3% |
| 2b — unfitted module reconstructions | scores worked out from data and published inputs | 71 | **28.4%** | 20.6% |
| 2c — calibrated, leave-one-out | how much of the calibration is structure | 18 | **41.7%** | 22.6% |

*The table has today's figures, and a test compares them with the report. The rest of this
section describes the tiers as they stood in September 2026.* Two of the four changed population in Wave 4 and again in PRs #119 and #122, so the
constant-population readings belong next to them: **Tier 2a is 23 at 7.7%, 21/23
within 15%** with the sweep's two reclassified rows held in place (28 at 8.0% with
Wave 4's five held in too, 29 at 10.0% with the TCJA-AMT row on top) — and, on
the *ledger's* mechanism rather than the sweep's, **27 at 5.6%, 25/27 within
15%**, which `run_validation_dashboard.py` computed from PR #130 until 2026-12-24.
**The natural guess there is wrong by a factor of three**: folding in all 16
`revised_target_entries` rows reads 37 at 15.5%, but 10 of those are sectoral
rows no runner ever declared fitted, so they were never in the tier to be moved
out of it. **Tier 2b is 57.4% / 29.9% over the 33 rows it held before PR #122**,
**56.6% / 29.9% over the 31 it held before PR #119**, and **65.7% / 40.5% over
the 26 it held before Wave 4** — *worse* than 61.8% / 38.0% — with its sectoral
subset unmoved throughout at **88.2% over the 14 it held**; Wave 7's step to
57.9% is the exception that has **no** composition reading, because no row
entered or left. Tier 2c was for three waves the mirror case: it *rose* 28.4%
→ 29.6% without a single derivation moving, and then **29.6% → 30.1%** in
Wave 7 with a derivation that did move — registered in advance, on a row whose
old figure was two errors canceling. A mean that
moves because the population moved has not improved, and a mean that moves
because a target moved has not measured the model. **Wave 5 moved only Tier 1**,
and it is the one tier where a moving mean *does* measure the model: 2a, 2b and
2c are unchanged to the decimal, and `run_loo.py --donor-matrix` is
byte-identical, because all three lanes worked at the out-of-sample margin
without touching a target or retuning a constant. **PR #121 did the same**, moving
one Tier 1 row and leaving 2a, 2b and 2c untouched; **PRs #119 and #122 moved 2a
and 2b by composition and 2c not at all** — `run_loo.py --donor-matrix` is still
byte-identical, checked independently on all four branches. Wave 5 also named a
hole in 2c: the suite has **no `Corporate` row**, so the module whose fitted base
turned out to be a stale vintage has never been cross-validated. **PR #120's memo
answered that `no`, and `loo.py` is not what is stopping it**: the module has one
fitted constant and had two benchmarks, one of them its own output, so re-deriving
the base from it would reconstruct the constant from itself — the leakage the
suite exists to catch, and `not cross-validatable` is the honest outcome.
**PR #122 shipped the substitute instead**: `biden_corporate_28_fy2022`, a second
*published* target the module is not fitted to, reporting in 2b at −62.9%. The
module now has two published benchmarks and one fitted constant and still nothing
cross-validating either — a smaller hole, honestly stated, not a closed one.

Distributional accuracy is separate from all of these: **six published tables,
with average gaps of 0.2 to 3.6 share points** (see
[above](#vs-tpc-tax-policy-center)). There is no single “validated within X%”
figure for this model, and any document that states one is wrong.

---

## References

These are the general sources. A source for one number is linked beside that number in the text.

### Academic Literature

1. **Saez, E., Slemrod, J., & Giertz, S.H. (2012)**. "The Elasticity of Taxable Income with Respect to Marginal Tax Rates: A Critical Review." *Journal of Economic Literature*, 50(1), 3–50.

2. **Gruber, J., & Saez, E. (2002)**. "The Elasticity of Taxable Income: Evidence and Implications." *Journal of Public Economics*, 84(1), 1–32.

3. **Dowd, T., McClelland, R., & Muthitacharoen, A. (2015)**. "New Evidence on the Tax Elasticity of Capital Gains." *National Tax Journal*, 68(3), 511–544.

4. **Amiti, M., Redding, S.J., & Weinstein, D.E. (2019)**. "The Impact of the 2018 Tariffs on Prices and Welfare." *Journal of Economic Perspectives*, 33(4), 187–210.

5. **Heckemeyer, J.H., & Overesch, M. (2017)**. "Multinationals' Profit Response to Tax Differentials: Effect Size and Shifting Channels." *Canadian Journal of Economics*, 50(4), 965–994.

6. **Diamond, P.A. (1965)**. "National Debt in a Neoclassical Growth Model." *American Economic Review*, 55(5), 1126–1150.

7. **Auerbach, A.J., Gokhale, J., & Kotlikoff, L.J. (1991)**. "Generational Accounts: A Meaningful Alternative to Deficit Accounting." In D. Bradford (ed.), *Tax Policy and the Economy*, vol. 5, 55–110. MIT Press for the National Bureau of Economic Research.

8. **Auerbach, A.J., & Kotlikoff, L.J. (1987)**. *Dynamic Fiscal Policy*. Cambridge University Press.

### Official Methodology Documents

9. **CBO (2014)**. "How CBO Analyzes the Effects of Changes in Federal Fiscal Policies on the Economy." Congressional Budget Office. https://www.cbo.gov/publication/49494

10. **CBO (2022)**. "Estimated Budgetary Effects of Public Law 117-169," September 7, 2022. Congressional Budget Office. https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf

11. **JCT staff (2017)**. "Estimating Changes in the Federal Individual Income Tax: Exploring Elasticities of Taxable Income." JCX-2-17, January 23, 2017. Joint Committee on Taxation. https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf

12. **CBO (2026)**. "The Budget and Economic Outlook: 2026 to 2036." Congressional Budget Office. https://www.cbo.gov/publication/62105

13. **JCT staff (2017)**. "The Joint Committee on Taxation Revenue Estimating Process." January 2017. Joint Committee on Taxation. https://www.jct.gov/getattachment/be0f945b-9749-45f7-b858-7b42f5674152/Revenue-Estimating-Process-January-2017-4969.pdf

14. **Treasury (2024)**. "General Explanations of the Administration's FY2025 Revenue Proposals (Green Book)." U.S. Department of the Treasury.

15. **TPC**. "Tax Model Resources." Tax Policy Center. https://taxpolicycenter.org/resources/tax-model-resources

16. **Yale Budget Lab**. "Methodology and Documentation." https://budgetlab.yale.edu/research

### Data Sources

17. **IRS Statistics of Income**. Individual Income Tax Statistics. Tables 1.1, 1.2, 2.1, 3.3 and 3.5, and Historic Table 2 by state. https://www.irs.gov/statistics/soi-tax-stats-individual-income-tax-statistics

18. **FRED**. Federal Reserve Economic Data. Federal Reserve Bank of St. Louis. https://fred.stlouisfed.org

19. **Mulcahy, A.W., Schwam, D., & Lovejoy, S.L. (2024)**. "International Prescription Drug Price Comparisons: Estimates Using 2022 Data." RAND, RR-A788-3. https://www.rand.org/pubs/research_reports/RRA788-3.html

20. **Cubanski, J., Neuman, T., & Freed, M. (2023)**. "Explaining the Prescription Drug Provisions in the Inflation Reduction Act." KFF. https://www.kff.org/medicare/explaining-the-prescription-drug-provisions-in-the-inflation-reduction-act/

---

## Appendix: Parameter Defaults

The website's [Parameters page](https://fiscal.lwilsesamson.com/parameters) lists every registered
parameter with its source, from `fiscal_model/parameter_registry.py`. These are the ones used most.

### Tax Parameters

| Parameter | Default | Source |
|-----------|---------|--------|
| Elasticity of taxable income, top bracket | 0.25, weighted by income (see [Behavioral Response](#behavioral-response)) | Saez, Slemrod and Giertz (2012) |
| Elasticity of taxable income, everybody else | 0.03, weighted by income | Joint Committee on Taxation, JCX-2-17, part IV |
| Capital gains elasticity, lasting | 0.72 at a 22% tax rate | Dowd, McClelland and Muthitacharoen (2015) |
| Capital gains elasticity, first year only | 1.20 at a 22% tax rate, on top of the lasting one | Dowd, McClelland and Muthitacharoen (2015) |
| Share of a tax year that arrives in its own fiscal year | 70% for rates, 45% for gains (see [When the Money Arrives](#when-the-money-arrives)) | Joint Committee on Taxation, JCX-67-17; CBO, letter of February 23, 2006 |
| Corporate tax, who bears it | Published shares by income class, 2031 | JCT memorandum, August 3, 2021, Table 4 |

### Dynamic Scoring Parameters

| Parameter | Value | Source |
|-----------|---------|--------|
| Output from a dollar of demand, in the quarter it is spent and over two years | 0.97 and 0.50 | CBO, working paper 2026-01, table 1 |
| Part of a dollar that is spent | 1.00 for purchases, 0.70 for benefits, 0.85 to 0.29 for households from the lowest third to the highest | The same, pp. 6 to 13, and CBO on the spending caps of 2023 |
| Hours for 1% more pay kept | 0.22 to 0.32 by group of earners | CBO, working paper 2026-06, table 1 |
| Hours for 1% more income after tax | −0.05 | The same |
| Output from 1% more hours, and from 1% more capital | 0.6% and 0.4% | CBO, working paper 2026-01, p. 15 |
| 10-year rate for one more point of GDP of debt | 0.019 points, once short-term rates have followed | The same, pp. 26 to 29 |
| Private investment for one more point on the 10-year rate | −4.6% | The same, p. 30 |
| Federal budget per dollar of output | 17.4 cents | CBO's rules of thumb, April 2026 |
| Share of the debt that pays a new interest rate | 19% in the first year, 87% in the tenth | The same, table 3 |
| Interest on the added debt | 3.8% a year | CBO's scenarios of discretionary spending, February 2026 |

`fiscal_model/data_files/economic_feedback/published_responses.csv` has all of them, and the site's
Parameters page lists them ([Dynamic Scoring](#dynamic-scoring)).
