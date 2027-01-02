# Scoring Methodology

> How the Fiscal Policy Calculator estimates budget impacts

This document says what the calculator does today. The plans in `planning/lanes/` say how a method was
chosen and what it replaced. For the older chapters that story is in
[`planning/METHODOLOGY_RECORD.md`](../planning/METHODOLOGY_RECORD.md).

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
18. [Carbon Tax](#carbon-tax)
19. [The Clean-Energy Credits of 2022](#the-clean-energy-credits-of-2022)
20. [IRS Enforcement](#irs-enforcement)
21. [Drug Pricing and Pharmaceutical Policy](#drug-pricing-and-pharmaceutical-policy)
22. [State-Level Modeling](#state-level-modeling)
23. [Overlapping Generations Model](#overlapping-generations-model)
24. [Spending Proposals](#spending-proposals)
25. [Uncertainty Analysis](#uncertainty-analysis)
26. [Comparison to Official Methods](#comparison-to-official-methods)
27. [Validation Results](#validation-results)
28. [References](#references)
29. [Appendix: Parameter Defaults](#appendix-parameter-defaults)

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
2. **Ten years**: the site scores **fiscal years 2026 to 2035**, the first ten years of CBO's February 2026 projection. One setting in `fiscal_model/edition.py` says which projection the site runs on, and so which ten years ([what happens when CBO publishes a new one](BASELINE_ROLLOVER.md)). A comparison runs on the ten years of its published figure instead, and its record names them and the projection it starts from (`ScorecardEntry.scored_window` and `scored_baseline`). ([The rules](VALIDATION.md#the-rules).) A policy made with the library and without a year starts in 2025. The IRS's figures are for calendar years and a score is for fiscal years ([When the Money Arrives](#when-the-money-arrives))
3. **Conventional Scoring**: Behavioral but not macroeconomic by default
4. **Dynamic Scoring**: Optional economic feedback, worked out from responses that CBO has published
5. **Three kinds of check, never averaged together**: comparisons where the calculator's amount was set from an existing figure for the policy, which test nothing; comparisons where it was worked out from data; and 54 option checks, each registered before it was first scored. The blind tests are reported apart from all three. See [Validation Results](#validation-results)

The [README](../README.md) lists the proposals on the website by policy area.

### The baseline is CBO's own table

The paths of the economy and of the budget are copied from the tables that CBO publishes as data files
in [`US-CBO/cbo-data`](https://github.com/US-CBO/cbo-data). Each file is pinned by its commit and its
SHA-256, so a change at the source cannot come in unseen.

| CBO's projection | Economy | Budget | Deficits, FY2025–2034 | Deficits, FY2026–2035 |
|---|---|---|--:|--:|
| February 2024 | copied | put together here | not CBO's | not CBO's |
| January 2025 | copied | copied | $21,092.1B | $21,758.3B |
| **February 2026**, which the site runs on | copied | copied | $22,139.6B | **$23,143.3B** |

The budget of the February 2024 projection is put together here, because CBO's data files leave that
one out. The nearest they have is of June 2024, which is another document with other deficits. So the
budget lines of February 2024, and any ratio of them to GDP, are not CBO's and should not be quoted. No
comparison depends on them: with every one of those lines raised by half, none of the comparisons moves.

The February 2026 projection is CBO publication 61882, *The Budget and Economic Outlook: 2026 to 2036*.
The copy gives that report's own totals: a deficit of $1,852.7 billion in 2026, $24,406.0 billion over
2027 to 2036 and $3,115.4 billion in 2036. The site shows $23,143.3 billion because it adds up 2026 to
2035 of the same table.

A score reads a projection in two ways: its amounts, and its rates of growth, inflation and interest. A
mistake in either moves scores. `fiscal_model.baseline.VINTAGE_SOURCING` works out from the files which
tables of each projection are copied, and `tests/test_cbo_baseline_transcription.py` holds the copies to
CBO's own totals.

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
returns_above = 2.67M        # have more ordinary taxable income than that
income_above = 2_020.8B      # only the part ABOVE the threshold

static_revenue = 0.026 × 2,020.8B = $52.5B
```

The score for fiscal 2026 to 2035 adds up the tax years, takes off the behavioral response, and counts the money in the fiscal years it arrives in.

Only income *above* the threshold is subject to the rate change. A filer earning $500K with a $400K threshold has only $100K of marginal income affected.

### The Incomes of a Year

The IRS counts incomes about two years after they were earned, and a score is about years to come.
`fiscal_model/income_classes.py` takes the IRS's 19 classes of income for 2023 to each year of a score.
Surtaxes, changes of the tax rates on gains, the 2017 law and every deduction or minimum tax that is
worked out on tax returns take their incomes from there, so all of them rest on the same ones.

- **All returns together have CBO's own amounts for the year:** its number of returns, its adjusted gross
  income (AGI) and its amount of each of seven kinds of income (*Revenue Projections, by Category*).
- **CBO and the IRS define a few of them differently.** Their ratio in 2022, the last year that CBO's file
  has as counted, holds in every year and for every projection. That is an assumption. The IRS has 1.003
  times CBO's wages, 1.016 times its business income and 0.975 times its capital gains. For the other kinds
  and for all income the ratio is between 0.998 and 1.001.
- **A class keeps its place among all returns.** Its income per return grows with the class's own mix of
  kinds (IRS table 1.4), each on CBO's path.
- **The highest incomes have CBO's shares.** CBO projects which part of all income the top 1, 5, 10, 25 and
  50% of returns have. One factor for each of the six groups between those lines moves the classes to within
  half a point of them. It is the same for every kind of income, which is another assumption.
- **What stays as in 2023** is how a class divides by filing status, how incomes are spread inside it and
  at which rates its gains are taxed. That everybody in a class has the same growth is an assumption too.

**CBO's amounts for 2023 are an estimate.** The IRS has since counted that year, and some came out
differently:

| Billions of dollars | The IRS, 2022 | CBO, 2022 | The IRS, 2023 | CBO, 2023 |
|---|--:|--:|--:|--:|
| Tax returns, in millions | 161.3 | 161.3 | 160.6 | 164.7 |
| All income | 14,834 | 14,822 | 15,286 | 15,347 |
| Wages | 9,769 | 9,739 | 10,235 | 10,260 |
| Business income | 1,582 | 1,557 | 1,496 | 1,701 |
| Interest and ordinary dividends | 233 | 233 | 482 | 287 |

So the growth of a kind of income is counted from what the IRS counted for 2023 to what CBO projects for the
year, and CBO's own 2023 plays no part in it. Interest is the widest gap. CBO's projection has less of it in
every year until 2031 than people had in 2023, and the calculator follows CBO.

| Kind of income | Part of all income in 2023 | Part of the income of returns with $1 million or more | Growth per return, 2023 to 2026 | 2023 to 2030 | 2023 to 2035 |
|---|--:|--:|--:|--:|--:|
| Wages | 67% | 30% | 10% | 26% | 46% |
| Business income | 10% | 28% | 24% | 44% | 71% |
| Interest | 3% | 8% | -30% | -12% | -2% |
| Qualified dividends | 2% | 6% | 9% | 11% | 44% |
| Capital gains | 6% | 25% | 66% | 46% | 64% |
| Pensions | 9% | 1% | 37% | 43% | 60% |
| Social Security | 3% | 0% | 28% | 58% | 100% |
| All income | 100% | 100% | 17% | 30% | 51% |

The income of the returns that had $1 million or more in 2023 grows by 32% to 2026, by 41% to 2030 and by
65% to 2035. That is more than all income, because 2023 was a weak year at the top. By the IRS's tables the
top 1% of returns had 22.7% of all income in 2022 and 20.8% in 2023, and CBO has them near 23% in every later
year.

**Two checks need no published score.**

- *Years that are over.* The tables of 2021 and 2022 can be taken to a later year with the IRS's own totals
  and shares, and set beside what the IRS counted there. The method misses the income above $1 million,
  $2 million and $10 million by 1.4% on average. Without the shares of the highest incomes it would miss by
  6.9%, and one rate of growth for all income misses by 38.4%.
- *CBO's income by tax bracket.* The method doesn't use it. The returns need one factor in each bracket to
  add up to it ([next section](#the-income-above-a-threshold)), and the closer these factors are to each
  other, the better incomes are spread over the brackets. They differ from their average by 1.9% in 2026,
  1.2% in 2030 and 2.1% in 2035. This check decided on the method. At one rate of growth for all income it
  is 5.2% in 2026.

A year after a projection's last one keeps its last shares, and its amounts grow with the projection's
nominal income. An older projection (2018 to 2022), on which some comparisons run, has neither kinds of
income nor shares on file. It takes those of June 2024, moved by what it expected itself for all income, and
its own capital gains. For the shares of a year before 2022 it takes those of 2022, because gains were at a
record in 2021 and no older projection expected that.

The [household file](#the-household-file) behind "Who pays" has the same amounts of each year, and CBO's
number of children and older people besides ([the families of a year](#the-families-and-the-law-of-a-year)).

The plan, with the ranges written down before the first score, is
[`planning/lanes/REVIEW_incomes_of_each_year.md`](../planning/lanes/REVIEW_incomes_of_each_year.md).

### The Income Above a Threshold

CBO publishes how much ordinary income each of the seven tax brackets holds in each year (*Revenue
Projections, by Category*, "Taxable Ordinary Income by Bracket"). Long-term capital gains and
qualified dividends have rates of their own and are not in it. One more point on a whole bracket is
therefore worth one percent of an amount that CBO prints. `fiscal_model/rate_base.py` reads the
amounts of the projection that a run is scored on.

A threshold inside a bracket also needs to know how the income of that bracket is spread. That comes
from the IRS's returns of 2023, sorted by taxable income, with the
[incomes of the year](#the-incomes-of-a-year). They are the returns behind the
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
| Factor for 2023 | 1.00 | 1.00 | 1.00 | 0.99 | 0.97 | 0.93 | 0.99 | 0.99 |
| Factor for 2026 | 0.96 | 0.95 | 0.94 | 0.98 | 0.98 | 0.97 | 0.99 | 0.96 |
| Factor for 2035 | 0.98 | 0.97 | 0.96 | 1.01 | 1.02 | 1.02 | 0.98 | 0.98 |

Nothing is fitted to bring the factors near 1. The returns have the incomes that CBO projects, and what is
left is what people deduct. The factors of 2025 to 2028 are lower because these returns leave out
what the 2025 law lets older people and people with tips, overtime or a new car deduct in those years.
In 2026 the returns have $534 billion more income than CBO and in 2029 $255 billion more, and CBO counts
$432 billion of these deductions in 2026 and none in 2029.

**A typed threshold** is in 2023 dollars and rises with CBO's adjusted gross income per return since
CBO's own 2023, so that nobody moves above it only because all incomes grow. $400,000 is $476,373 in 2026
and $616,725 in 2035. Held at $400,000, the 39.6% rate would raise about a quarter more over the ten years.
**A bracket of the law** starts where CBO's tax parameters (publication 53724) put it in each year. A
year that CBO's table does not have takes the nearest one, moved by the growth of incomes.

The plan, with the ranges written down before the first run, is
[`planning/lanes/REVIEW_income_above_threshold.md`](../planning/lanes/REVIEW_income_above_threshold.md).

### The Base of a Surtax

A surtax falls on all income, gains and dividends included, and CBO's amounts by bracket leave those
out. Its base is what the IRS's classes of income have above the threshold in each year
([The Incomes of a Year](#the-incomes-of-a-year)). Taxable income is what is left of a class's income after
deductions. They grow per return by one factor in every class, the one that leaves CBO's amount of
taxable income. Over fiscal 2026 to 2035, on the February 2026 projection, all AGI averages 1.445 times what
the IRS counted for 2023 and all taxable income 1.434 times. A base that the caller supplies is used as given.

The first plan for the growth of a class, with its ranges, is
[`planning/lanes/REVIEW_surtax_incomes_by_kind.md`](../planning/lanes/REVIEW_surtax_incomes_by_kind.md).
The older app's payroll tax above a typed amount reads the same tables and lets all income grow at one
rate.

**Adjusted gross income or taxable income (`income_measure`).** IRS table 1.1 sorts returns into classes
of adjusted gross income (AGI) and prints both total AGI and total taxable income for each class. The
base is `Σ max(0, average income above the floor − T) × N`, so the average has to be the same kind of
income as the threshold `T`. A comparison reads the kind its source names, under one rule
(`AGI_BASE_RULE` in `fiscal_model/validation/core.py`). Five option checks read AGI because their text
does: both alternatives of CBO's Option 46 (publication 60557, report p. 56), alternatives 3 and 4 of
its Option 13 (publication 58164, report p. 72), and the surcharge in the House's 2021 bill. The others
read taxable income, and a source that leaves the question open keeps taxable income, with the doubt
recorded on the row. On the website the Millionaires Surtax Act, the surtax of the Working Americans' Tax
Cut Act and the 3-point surtax above $2 million read AGI, and the other two surtaxes read taxable income.
For the Medicare surcharge that is an approximation, because the tax it is modeled on falls on wages and
net investment income. AGI would add business profits, pensions and retirement withdrawals to those, and
taxable income subtracts deductions from them.

The choice matters most at low thresholds. The 125.3 million returns above $20,000 in 2023 average
$92,658 of taxable income and $120,414 of AGI. With Option 46's separate floors for joint and other
returns, the AGI base is 1.41 times the taxable one.

**With or without gains and dividends (`ordinary_income_base`).** Long-term capital gains and qualified
dividends have tax rates of their own. A change in the ordinary rates does not reach them, and it is
priced on CBO's brackets, which leave them out ([above](#the-income-above-a-threshold)). A surtax on all
income does reach them. This switch says which of the two a change is. The default,
`DEFAULT_ORDINARY_INCOME_BASE` in `fiscal_model/policies_core.py`, is a change in the ordinary rates, and
the `TaxPolicy` class, the older app's Tailor, the API, the website's Tailor, Build and Ask all read it. A
surtax on all income sets `ordinary_income_base=False`, and `IncomeSurtaxPolicy`, the class for a surtax
with several steps or a later start, has it set. An AGI base already contains gains and dividends, so the
constructor refuses `income_measure="agi"` together with `ordinary_income_base=True`. People answer a
surtax in two ways, one for gains and one for other income
([Surtaxes on All Income](#surtaxes-on-all-income)).
`python scripts/cold_holdout.py --ordinary-base` prices every income tax row both ways.

**A threshold inside an income class.** The IRS prints one row for everyone with income between $200,000
and $500,000: a count of returns and a total of income. To score a surtax above $400,000 the model has to
say how many of those returns, and how much of that income, sit above it. It fits a Pareto curve to each
class, bounded by the class's own floor and ceiling and chosen so that it gives the class's count and
total, and reads both shares off the curve (`fiscal_model/data/class_density.py`). No constant is typed
in. In a later year the floor and the ceiling of a class rise with its income per return. In the $200,000
to $500,000 class for 2023, 11.3% of returns lie above $400,000 and they hold 17.5%
of the income, which puts their average at about $445,000.

**Amounts by filing status (`threshold_by_filing_status`).** A tax bracket or a surtax can start at one
amount for joint returns and at another for everyone else. This field holds the amounts for the statuses
that a source names, and every other status takes `affected_income_threshold`. Each class of table 1.1 is
divided among the four statuses in the proportions of IRS table 1.2
(`IRSSOIData.get_bracket_distribution_by_status`). Only the proportions come from table 1.2, because it
counts the income of all returns ($11,944.4B) and table 1.1 that of taxable returns ($11,625.3B). Where a
source names only two amounts, `FILING_STATUS_THRESHOLD_RULE` (in `fiscal_model/validation/core.py`)
reads them the way the law on the net investment income tax does (IRC §1411(b)): joint returns take the
joint amount, and separate, head-of-household and single returns take the single amount.

#### How a threshold moves (`threshold_indexation`)

| Value | The threshold | Who gets it |
|---|---|---|
| `"income"` | rises with CBO's adjusted gross income per return | the default: every proposal on the website except the two below, every Tailor run, and every comparison on ordinary rates whose source states a dollar amount of its own |
| `"statutory"` | is read from CBO's tax parameters for each year and filing status. For a surtax on AGI, that year's standard deduction and personal exemptions are added to it | the comparisons whose own sources describe a bracket of the law, and CBO's two surtaxes above the standard deduction (2022 volume, Option 13) |
| `"prices"` | rises with CBO's chained consumer price index from the first year of the tax | CBO's two surtaxes above dollar amounts (2024 volume, Option 46) and the Budget Lab at Yale's |
| `"cpi_u"` | rises with the consumer price index for all urban consumers from the first year of the tax | the surtax of the Working Americans' Tax Cut Act, whose text says so |
| `"nominal"` | stays the same in dollars | the Millionaires Surtax Act and the House's 2021 surcharge. The bill has no inflation adjustment, and no description of the surcharge that could be opened mentions one |

A surtax and a change of the ordinary rates both take the incomes to the year being scored and set that
year's thresholds against them. The growth of incomes has two parts, more returns and more income on
each, and only the second moves anybody across a threshold. So a typed amount, which is in 2023 dollars,
rises with CBO's adjusted gross income per return, for a surtax on taxable income too.

**Which comparisons read the schedule is fixed by a rule** (`STATUTORY_BRACKET_SCHEDULE_RULE` in
`fiscal_model/validation/core.py`): those whose own source describes the threshold as a bracket of the
ordinary income tax. The record names the bracket by its number, and the schedule supplies the four dollar
amounts of each year. An amount that a source states in its own words stays where the source put it,
however close it is to the floor of a bracket. The schedule is CBO's own (publication 53724,
`fiscal_model/cbo_tax_parameters.py`), in the edition that goes with the projection being scored. The
oldest edition on file is of June 2024, and the comparisons on the February 2024 projection use it.

### What the Alternative Minimum Tax Takes Back

A return pays the higher of two taxes: the regular one and the alternative minimum tax (AMT),
which has two rates of its own. When the ordinary rates go down, the regular tax of some returns
falls under their AMT, and they keep only part of the cut. When the rates go up, a return on the
AMT pays nothing more until its regular tax has caught up. A surtax is added to both taxes, so the
AMT takes nothing back from it.

`fiscal_model/amt_on_rate_changes.py` works this out on the returns that price the deduction for
state and local taxes ([SALT Cap](#salt-cap)): the IRS tables of 2023 with
the [incomes of the year](#the-incomes-of-a-year). Each return gets the change on its own ordinary income above
the threshold, and the higher of the two taxes is taken again. The share of the change that is left
multiplies the static effect of the year.

The 2025 tax law leaves almost nobody on the AMT, so on today's law it takes nothing from a rate
increase. A large cut brings it back. Of the five-point cut of every rate it takes $1,056.5B over
ten tax years, out of $7,656.9B, and $28.4B of the two-point cut above $50,000, out of $1,790.9B.

The [household file](#the-household-file) starts from a Census survey and works the same thing out
family by family. For 2026 it gives about the same: the AMT takes 14.0% of the five-point cut there
and 14.5% here, and 2.5% and 2.1% of the two-point cut.

CBO's older options were priced on the law before that, in which the AMT came back in 2026. There
it takes 12.7% of one more point on every rate in 2026. The Joint Committee's worked example of the
same change has 11% for tax year 2015: $7.3B of $65.6B
([JCX-75-15](https://jct.gov/getattachment/0308b4da-ff48-4e9e-92f6-3592eb6a45ac/x-75-15-4776.pdf),
p. 41).

**What is left out.** The returns stand for groups of taxpayers, and special deductions that put
single people on the AMT are not in the tables. On the older law they give $48B to $51B of AMT in
2026, where CBO has $76B to $83B, and on today's law none, where CBO has $7B. So the calculator
takes back too little rather than too much. The score also leaves out that a lower tax leaves less for
the credits that only lower it. In the household file the child credit loses $1.7B that way to the
five-point cut in 2026, and nothing to the two-point cut.

### Data Source: IRS SOI

We use IRS Statistics of Income (SOI) Table 1.1, Table 1.2, Table 1.4 and Table 3.3 to obtain:
- Number of returns by income bracket
- Total taxable income by bracket
- Tax liability by bracket
- The **filing-status composition** of each AGI class (Table 1.2, tax year 2023)
- How much of each **kind of income** an AGI class has (Table 1.4, tax years 2021 to 2023, in
  `income_by_kind.csv`)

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
(`TaxPolicy.resolve_soi_base_tax_year`; confirmed by the `irs_soi` row of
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
from its [classes of income](#the-base-of-a-surtax). The rates are federal only; state and payroll rates
are not in them.

| One more point on income above (2023 dollars) | The response takes, tax years 2026 to 2035 |
|---|--:|
| $0 | 3.7% |
| $50,000 | 6.3% |
| $200,000 | 12.9% |
| $400,000 | 19.0% |
| $1,000,000 | 23.6% |

Tax Foundation gives 0.25 to income in the top bracket and none to the rest
([methodology, July 2026](https://taxfoundation.org/wp-content/uploads/2026/07/ModelMeth26.pdf), p. 4), and
the Tax Policy Center's elasticity rises with income to 0.25 for the top 0.1%
([description](https://taxpolicycenter.org/projects/resources/tax-model-resources/brief-description-tax-model)).

**The top is the least certain part.** CBO has priced more points on the two highest brackets in three
volumes. Its figure is 79% of what the calculator has before anyone responds in the volume of 2018, 78%
in that of 2020 and 65% in that of December 2026. The calculator keeps 80%, 78% and 82%, so on the
newest one it is 26% over CBO ($446.6B against $353.3B). CBO prints no size for the response, and its
page on the option ([62984](https://www.cbo.gov/budget-options/62984)) does not say what changed.

A change in ordinary rates uses this formula for all of its income. A surtax uses it, with the same two groups and in the form for larger changes, for the income that is not gains or dividends ([Surtaxes on All Income](#surtaxes-on-all-income)). Capital gains, corporate, payroll, estate, credit, tax-expenditure and tariff policies each have a response rule of their own, described in their sections below, and never read `w`. A `TaxPolicy` that is not an income tax rate change keeps the flat 0.5, which has no source. None of the proposals on the website takes a response from it.

#### The sign of a response

The engine takes a year's spending less its revenue before anybody responds, and then adds the response.
A policy's response is worked out from the revenue effect of that year (`estimate_behavioral_offset`), so
its sign has a meaning:

- a response with the **same sign** as the revenue effect **shrinks** the score. A higher tax raises less,
  because its base shrinks, and a tax cut loses less, because its base grows. For a change in income tax
  rates the result is `static × (1 − ETI × w)`;
- a response with the **opposite sign enlarges** it;
- a response larger than the revenue effect would turn the score around.

Every kind of policy follows the first rule, except where a source describes a response that raises
revenue. Under a limit on the tax benefit from gifts to charity, people who give less also deduct less, and
CBO says so of the same design (its discussion of Option 49, `cbo.gov/budget-options/58635`).
`TaxExpenditurePolicy` therefore looks up the direction for each reform, by the tax break and by what is
done to it (`OFFSET_DIRECTIONS`), with the sentence of the source beside it. Where no source says that the
response raises revenue, it shrinks the score. The Joint Committee's amounts for tax breaks leave out any
response (JCX-48-24, p. 12), so what is added here is all of it.

| Change to a tax break | Response, as a share of the revenue effect | Where the size comes from |
|---|---|---|
| Ending the deduction for mortgage interest | 14.5%, shrinks the score | Poterba and Sinai (NBER working paper 14253, section 6.1 and Table 8): $72.4B if nobody responds and $61.9B once people use savings to pay down the loan |
| A 28% limit on the benefit from gifts to charity | 20%, enlarges it | the price elasticity of 0.5 in CRS R40518 (p. 27), applied to every tax return at [the limit](#the-limit-on-gifts-to-charity) in each year. Under a 15% limit the share would be 11% |
| The state and local tax (SALT) deduction | none | CBO and Yale's Budget Lab describe the direction, and neither gives a size |
| A limit on the exclusion for employer health coverage | none | CBO describes the direction (publication 60557, pp. 66–67) and gives no size. One tuned comparison of an old cap still adds 20%, an assumption |
| Retirement saving | none | CBO gives a size for one part of the response only ([December 2018](https://www.cbo.gov/budget-options/2018/54799)). No page uses it |
| Any other change to a tax break in this class | gifts 40%, mortgage interest 10% | assumptions (`BEHAVIORAL_ELASTICITIES`). No page and no comparison uses them |

Six kinds of policy add no response of their own: money for the IRS, the write-off of equipment, the limit
on the employer health exclusion, the monthly child credit, the limit on what people owe and the SALT cap.
Their own sections say what that leaves out. A bill that cuts one tax and raises another, such as the Keep Your Pay Act, is
judged by the part that people respond to.

`tests/test_offset_sign_contract.py` gives every class a gain and a loss of $100 billion and checks the
sign. It fails when a class with a response is missing from its list. The capital gains module works out
its response bracket by bracket, so it is checked on whole scores, as `scripts/audit_offset_signs.py`
prints them for every class.

### ETI Values in the Literature

| Source | Estimate | What it covers |
|--------|----------|----------------|
| [Saez, Slemrod and Giertz (2012)](https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf) | 0.12 to 0.40 | The standard review's range for the best long-run estimates; it uses 0.25, about the middle, in its examples |
| [Gruber and Saez (2002)](https://www.nber.org/papers/w7512) | 0.40 | All taxpayers; 0.57 for incomes above $100,000 |
| [Joint Committee on Taxation (January 2017)](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf) | 0.1 to 0.4 | Its reading of most studies that compare groups before and after a tax change |

The Joint Committee's staff use elasticities that rise with income and do not publish
the values. The same document reports its own measurement where the old 15% bracket ended, 0.00 to
0.06, and warns against using zero for high incomes. No published figure was found for the elasticity CBO or the Treasury uses.

**Default**: 0.25 for people in the top ordinary bracket and 0.03 for everybody else. A policy's
`taxable_income_elasticity` is the first, and the second moves in proportion.

### Capital Gains: Realizations Elasticity

People choose when to sell, so they take fewer gains when the tax rate on them rises. Studies report a
**realizations elasticity**: the percentage change in the gains people take over the percentage change in
the *tax rate*. In the form behind those studies, each point of tax cuts gains by the same percentage
(CRS R48562, *Boundaries on the Long-Run Realization Response to Changes in Capital Gains Taxes*, 2025,
pp. 1 and 13):

```
R₁ = R₀ × exp(−b × (τ₁ − τ₀))        b = elasticity / reference rate
```

The elasticity at a rate `τ` is then `b × τ`. It rises with the rate, so the top bracket responds more
than the 15% bracket to the same number of points. Past the rate `1/b` a further increase loses money.

One set of values serves every proposal and every comparison:

| Parameter | Value | What it is |
|---|--:|---|
| `persistent_elasticity` | 0.72 | the lasting response |
| `transitory_elasticity` | 1.20 | what comes on top of it in the first year |
| `elasticity_reference_rate` | 22% | the tax rate at which the two are read, the one to which CRS converts the estimates in its Table 4 |

They give `b` = 3.27, and revenue peaks at a rate of 30.6%.

**Where the lasting elasticity comes from.** It is the Treasury's. CRS prints 0.72 at a 22% rate for the
Treasury and 0.68, a `b` of 3.1, for the Joint Committee
([R41364](https://www.everycrsreport.com/reports/R41364.html), March 2026, Table 1). The eight studies that
CRS converts to the same rate run from 0.22 to 0.98 (R48562, Table 4). The highest is Dowd, McClelland and
Muthitacharoen (2015). That study prints 0.72 too, for the average rate in its own data, about 17%. Its
authors have since corrected a coding error that moved it to 0.78, which is 0.98 at 22%. A newer study by two
of them gives 0.71 at 22% (Dowd and McClelland, 2024).

**The first-year elasticity is an assumption.** Its size, 1.2, is from the study of 2015. There it is the
whole response to a rate that changes for one year. The calculator adds it to the lasting response, in the
first year of a change that lasts. The study's equation has a separate term for a change since the year
before, which is what the calculator's addition stands for. In the
[working paper of 2012](https://www.cbo.gov/sites/default/files/112th-congress-2011-2012/workingpaper/43334-taxelasticitycapgains.pdf)
(Table 5) that term is 5.3% of gains for each point of tax. The calculator's is 5.5%. CRS gives no first-year
response for the Treasury or the Joint Committee.

The owner of the project fixed both values in September 2026 (Decision 3 in
[`planning/MODELING_IMPROVEMENT.md`](../planning/MODELING_IMPROVEMENT.md)). The sources are set side by side
in [`REVIEW_gains_response_source.md`](../planning/lanes/REVIEW_gains_response_source.md).

The first-year response is people moving a sale from one year to another. It applies in the first year
only, and only to gains whose timing a taxpayer can choose: net long-term gains, 87.7% of the base in 2023
(IRS table 1.4A). Qualified dividends and the gains that funds pay out have no such choice. In a year when
gains are high beside dividends the share is higher, 97.4% in 2026.

**The base is IRS table 3.5**, which prints for every income class how much income was taxed at each of
the special rates, and the tax on it. A change applies to each bracket's own rate. For 2023, with the net
investment income tax (NIIT) added where the class lies above its threshold:

| Bracket | Gains and qualified dividends | Rate |
|---|--:|--:|
| 0% | $66.8B | 0.0% |
| 0% + NIIT | $13.9B | 3.8% |
| 15% | $81.1B | 15.0% |
| 15% + NIIT | $263.1B | 18.8% |
| 20% + NIIT | $682.6B | 23.8% |
| **Total** | **$1,107.7B** | |

**Each year has the gains that CBO projects** (`gains_in` in `fiscal_model/income_classes.py`). A class's gains
and qualified dividends each grow on CBO's path, with the factor of the class's [group of
returns](#the-incomes-of-a-year). One more factor, the same for every class, gives all classes together the
amount of CBO's line for income taxed at the special rates, in the IRS's definition. The path is not steady,
because 2023 was a low year (gains of $1,286.0B in 2022, an estimated $981.4B in 2023 and $1,290.9B in 2024) and
CBO brings gains back toward their usual share of the economy:

| Year | 2023 | 2026 | 2027 | 2028 | 2029 | 2030 | 2032 | 2035 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Gains and qualified dividends at the special rates | $1,074B | $1,747B | $1,688B | $1,608B | $1,580B | $1,601B | $1,698B | $1,906B |

- The first year in the table is CBO's estimate as well. The IRS counted $1,107.7B for 2023.
- In 2022, the last year that CBO has as counted, the IRS's amount at the three rates is 5.3% below CBO's line,
  and it stays that much below it. Gains taxed at 25% and 28% are 1.5 points of that. The rest is unexplained.
- A class keeps the split by bracket that it had in 2023, and the people above a threshold are those above
  it in 2023.
- CBO's detail of June 2024 has no line for the two together. There the total is what the two give.
- A comparison with an older estimate takes the gains that CBO projected before that estimate was made
  (`fiscal_model/projections_by_date.py`), in the IRS's definition too. CBO's report of September 2020 prints no
  amounts of gains by year. News reports have its amount for 2021, and the report says that gains return to
  their usual share of the economy by 2030. The straight line between the two is an assumption.
- An amount that the caller supplies is used as given.

What people hold and have not sold, the share of it that they sell in a year and the gains at death stay on
household wealth, for which CBO publishes no projection. In the Federal Reserve's Distributional Financial
Accounts it rose by 5.80% a year from 1998 to 2024.

**A closed year checks the path.** From 2022 to 2023 the IRS's amount at the special rates fell by 16%.
CBO's line for the two years falls by 19%, and household wealth grows by 5.8%. The plan, with the ranges
written down before the first score, is
[`REVIEW_gains_on_cbo_path.md`](../planning/lanes/REVIEW_gains_on_cbo_path.md).

**Sales made a year early.** Before a higher rate people sell sooner, and the
first-year part of the response takes those sales out of the year the change starts.
They are made in the year before and pay today's rate there. With a lower rate people
wait, and the year before loses that tax. It is worked out from the same elasticities
as the first-year part, and it arrives like any other tax on gains, 45% in its own
fiscal year and 55% in the next
([lane record](../planning/lanes/REVIEW_income_tax_timing.md), section 7). For a change
that starts in January of the first scored year, only the 55% falls in the ten years.

**Comparisons without early sales.** Two published figures leave no time to sell before the higher rate. CBO
says so about its figure of 2018 ([page](https://www.cbo.gov/budget-options/54788)). The Treasury's proposal of
2021 was to start on the day of its announcement. Their comparisons leave out the first-year part. The first is
2.1% under its figure and the second 3.3% over. With the first-year part they would be 17.2% and 21.2% under.
Every other comparison and every page counts early sales (`EARLY_SALES_RULE` in
`fiscal_model/validation/preregistered.py`).

**What CBO's figures imply.** CBO has priced two more points on every gain in five volumes, and the Joint
Committee made those estimates. Of the five texts only that of 2018 says what it assumes about early sales.
On the gains that CBO projected each time, the five figures imply these lasting elasticities at a 22% rate:

| CBO's volume | If nobody sells early | With the first-year part |
|---|--:|--:|
| 2018 | 0.71 | 0.65 |
| 2020 | 0.68 | 0.63 |
| 2022 | 0.66 | 0.59 |
| 2024 | 0.72 | 0.66 |
| 2026 | 0.66 | 0.59 |

So the one figure that says what it assumes comes to 0.71, close to the 0.72 in use. If nobody sells early, all
five lie around the 0.68 that the Congressional Research Service gives for the Joint Committee. The figure of
2026 ([page](https://www.cbo.gov/budget-options/62992)) was part of the blind test of that volume and is in no
average. The calculator gives $92.7B where CBO has $129.0B, 28.1% under. The Treasury's figure of 2024 is for a
rate of 39.6% above $1 million from the day the law is enacted, which leaves time to sell. There the calculator
is 15.0% over, and would be 48% over without the first-year part. Neither value is set from these figures, which
would then test nothing. `tests/test_receipts_timing.py` works them out again.

### Surtaxes on All Income

A surtax on total income reaches wages, business income, gains and dividends alike, and
people answer differently for each. `fiscal_model/surtax.py` splits the income above the
threshold into two parts. The plan is
[`planning/lanes/REVIEW_congress_surtax.md`](../planning/lanes/REVIEW_congress_surtax.md).
[The Base of a Surtax](#the-base-of-a-surtax) says how much income is above the threshold in
each year.

- **Gains and dividends** respond as in the section above, with the same lasting and
  first-year elasticities and the same effect of unsold gains on later sales. The gains that
  respond are the same in each year as on the pages about capital gains. The IRS tables
  on gains have no filing status, so each income class's gains are shared by the AGI of each
  status in it. All the gains of the people above the threshold count, because each of their
  sales is taxed at the higher rate. On the Millionaires Surtax Act this part takes $935.8B
  of the $2,316.9B that the tax would raise on the incomes of 2027 to 2035 before anybody
  responds.
- **Other income** responds with the elasticity of 0.25 where people are in the top bracket
  for ordinary income, and of 0.03 below it. Each dollar that is no longer reported loses
  today's rate `τ` plus the surtax `s`. For a small change this is the formula of
  [ETI](#elasticity-of-taxable-income-eti). It takes another $479.6B:

```
lost per dollar of income = (τ + s) × (1 − ((1 − τ − s) / (1 − τ))^0.25)
```

- **Steps.** Where a surtax has several thresholds, people above the highest one respond to
  the whole added rate, and not to each step by itself.
- **The first year.** `first_tax_year` is the first year of the tax where that comes after
  the first year of the ten that are scored. Sales that people make early to beat the tax
  are missing in that year and pay today's rate in the year before. On the Millionaires
  Surtax Act, which starts in 2027, that brings $71.5B at today's rates in fiscal 2026 and
  2027.
- **When the money arrives.** The tax on gains and on other income arrives
  [as for other changes](#when-the-money-arrives), so the last year's tax falls partly
  outside the ten years.

**How far from the published figures.** The five option checks on surtaxes are 11.5% off on
average. Three are under their figures, by 5.4% to 42.5%, and two are over, by 0.3% and 2.5%. The largest gap
is the surcharge the House passed in 2021, of 5% above $10 million and 8% above $25 million,
where the two responses take 76% of what the calculator says the tax would raise before them.
The Joint Committee does not print its own response. The Budget Lab at Yale has $1.5 trillion
for a surtax of 10 points above $1 million, and the calculator has $926.0B for the same design.
With the response of gains in the Budget Lab's
[public code](https://github.com/Budget-Lab-Yale/Tax-Simulator/blob/main/src/behavior/kg/62.R)
in place of its own, and none of other income, the calculator gives $1,587B.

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
  income classes and four filing statuses, with who itemizes and with the [incomes of the
  year](#the-incomes-of-a-year). Each group of returns owes today's tax or the limit,
  whichever is smaller.
- **Today's tax** has CBO's brackets and standard deduction for the year, and the five
  deductions that the 2025 law put beside it (`fiscal_model/additional_deductions.py`). The
  one for people of 65 and over follows the law's own amounts. Those for tips, overtime and
  car loans end after 2028 and are what people claimed for 2025, by income band, in
  Treasury's data. The one for gifts of people who do not itemize is a share of income, set
  so that it costs what the Joint Committee on Taxation expects for fiscal 2027, $7.8B
  ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)). People who itemize deduct
  only gifts above 0.5% of income, as in the scores of the [SALT cap](#salt-cap).
- **Income** under the limit counts the Social Security benefits that are not taxed. The IRS
  tables say which returns belong to someone of 65 or over, and the Census Bureau's survey
  says what they receive. What they receive grows with what CBO projects that Social
  Security pays, and the number of returns with benefits is set so that the taxed part comes
  to CBO's projection of it.
- **The child credit** comes after the limit. A family that owes less than its credit is
  paid only a part of the rest, so a lower tax also takes some of the credit away. How many
  children there are, by filing status and income class, comes from the survey, and so does
  the part of them who [bring the credit](#who-needs-a-social-security-number).
- **Other credits** take the same share of the tax that is left as they do today. A part of
  them is paid out when the tax falls. The IRS's Table 3.3 gives that part for each income
  class.
- **No response is added.** The Joint Committee measured an elasticity of taxable income of
  0.00 to 0.06 where the old 15% bracket ended
  ([JCX-2-17](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf),
  part IV).

**Checks.** Today's tax before credits comes within 1.1% of CBO's projection in every year
and is over it in all of them. The child credit of 2026 comes to $124.5B, of which $36.0B is
paid as a refund. The Joint Committee has $127.6B and $46.6B for fiscal 2026
([JCX-56-26](https://www.jct.gov/getattachment/ad090bc6-988c-4aaa-ad6f-f067db5a6104/x-56-26.pdf)).
With 50% more children on the returns of single parents, the limit costs $0.6B a year less.

**The score.** The limit costs $1,522.8B over FY2026–2035. In 2026 it lowers the tax of 69.4
million returns. Over calendar years 2026 to 2035 it costs $1,578.5B, and that is the figure
to set beside Tax Foundation's, which has whole calendar years. Tax Foundation has
[$1,563.0B](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/)
and Penn Wharton
[$1,366.5B](https://budgetmodel.wharton.upenn.edu/p/2026-03-16-working-americans-tax-cut-act-revenue-and-distributional-effects/).
The first score was $1,505.7B, 3.7% under Tax Foundation's figure, and was written down
before either figure was opened. It left out the credits that are paid out and four of the
five deductions. Every correction since then was planned in writing before it was made. The
score is now 1.0% over Tax Foundation's.

**The bill's surtax** raises $922.0B here, $1,476.7B by Tax Foundation's estimate and
$1,630.4B by Penn Wharton's. Most of that gap is the response of gains and dividends, as in
the section above. So the whole bill adds $600.9B to the deficit by these scores and $86.4B
by Tax Foundation's, and it lowers the deficit by $263.9B by Penn Wharton's.

**What is left out.** Returns with less than $15,000 of income in 2023, which owe almost
nothing. Income earned abroad that is not taxed, which the bill counts. A family's whole
income stands in for its earnings in the refund of the child credit.

### A Larger Standard Deduction

The Keep Your Pay Act (S. 4042) would raise the standard deduction to $37,500 for one
person, $56,250 for a head of household and $75,000 for a couple. In 2026 it is $16,100,
$24,150 and $32,200. The bill also has the monthly child credit of the [American Family
Act](#the-american-family-acts-monthly-credit-against-todays), a larger earned income credit
for workers without children, and rates of 41% and 43% in place of 35% and 37%.
`fiscal_model/keep_your_pay.py` adds up the four parts, and
`fiscal_model/standard_deduction.py` prices the deduction and the rates ([lane
record](../planning/lanes/REVIEW_congress_keep_your_pay.md)).

- **The returns** and today's tax are those of the section above, with the same deductions
  beside the standard one. Each group of returns takes the standard deduction or itemizes,
  whichever leaves the lower tax, under today's law and under the bill. Of the returns with
  at least $15,000 of income in 2023, 21.2 million itemize in 2026 under today's law and 3.8
  million under the bill. Those who stop may deduct up to $1,000 of their gifts beside the
  larger deduction, or $2,000 for a couple.
- **The alternative minimum tax** allows no standard deduction, so it takes part of a larger
  one back from the people who owe it.
- **The order.** Today's child credit ends first. The deduction is priced on the tax before
  that credit, and the higher rates on the income that is left after the deduction. Penn
  Wharton starts with the deduction. In its order $126.5B moves from the deduction to the
  child credit, and the total stays the same.
- **Other credits** take the same share of the tax that is left as they do today, and part
  of them is paid out, as in the section above. If nobody lost any of them, the deduction
  would cost 3.9% more, and the limit in the section above 9.4% more.
- **The two credits** are worked out for each family in the Census Bureau's survey, like
  [the credit of 2021](#the-2021-credit-for-workers-without-children-against-todays). The
  monthly child credit has the bill's later base years, so $300 is the amount for 2026. A
  worker without children would get 15.3% of up to $9,820 of earnings, at most $1,502 in
  2026 against $664 today, from age 19 and with no upper age limit.
- **The higher rates** start from CBO's income in the two brackets, as [on the pages about
  tax rates](#the-income-above-a-threshold). They raise about 6% less here than they would
  alone, mostly because the larger deduction leaves less income in the two brackets.
- **The response.** People respond to the higher rates as on those pages, which in 2026
  takes back 18.1% of what they raise. No response to the larger deduction is added. The
  Joint Committee measured an elasticity of taxable income of 0.00 to 0.06 at incomes it
  reaches.
- **When the money arrives.** Of a year's deduction 70% counts in the same fiscal year, of
  the monthly child credit nine months, and of the credit for workers without children a
  tenth ([shares](#when-the-money-arrives)).

**Checks.** Today's tax before credits is up to 1.1% over CBO's projection, as in the
section above. The same code gives $1,192.3B for the larger deduction in the 2025 law, over
tax years 2025 to 2034, where the Joint Committee has $1,424.7B
([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)). That is 16.3% under, and
the plan had allowed 15%. Two things explain it. The committee's amounts fit an order in
which the relief from the alternative minimum tax comes before the deduction, which would
give $1,358.8B. If nobody lost any other credit either, the result would be $1,460.0B.

**The score.** The bill costs $5,786.0B over FY2026–2035: $5,502.8B for the deduction,
$1,389.5B for the child credit and $90.8B for workers without children, less $1,197.2B from
the higher rates. [Tax
Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/)
has $6,712.5B, the [Budget Lab at
Yale](https://budgetlab.yale.edu/research/senator-bookers-keep-your-pay-act) about $5.4
trillion and [Penn
Wharton](https://budgetmodel.wharton.upenn.edu/p/2026-03-11-the-keep-your-pay-act-budgetary-and-distributional-effects/)
$4,985.0B. The calculator's first score, $6,118.3B, was written down before any of the three
was opened. It moved with the change in [when the money arrives](#when-the-money-arrives)
and in how much people below the top bracket respond, with the [household
file](#the-household-file) six times, with [the income above a
threshold](#the-income-above-a-threshold), with the floor under itemized gifts and with [the
incomes of each year](#the-incomes-of-a-year).

Tax Foundation's estimate has whole calendar years. Over calendar years 2026 to 2035 it
costs $5,950.7B here. That is 11.3% under Tax Foundation's, mostly because of the child
credit, where Tax Foundation is 29% over the calculator and 42% over Penn Wharton. The
deduction is 2.9% under Tax Foundation's, and the higher rates raise 16.1% more. More than
half of the distance to Penn Wharton is timing. It counts most of a year's tax cut in the
next fiscal year, when refunds are paid. On its timing the calculator's three tax cuts come
to $6,475.5B, and Penn Wharton has $6,430.8B.

**The table of who pays** adds up the families of the [household file](#the-household-file),
before people respond. The survey does not say who itemizes, so what the deduction gives and
the rates take is scaled to the amount from the returns, in each of the 15 income classes.

**What is left out.** Returns with less than $15,000 of income in 2023, and estates and
trusts, which also pay the two highest rates. The bill's payments to Puerto Rico and the
other territories, and its choice of an earlier year's income for the two credits.

### Step-Up Basis at Death

Under current law nobody pays income tax on the gain in what a person leaves at death, so holding an
asset until then avoids that tax entirely.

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

The older factory, `create_eliminate_step_up_basis`, carries a typed amount of $43.6B a year. No page
uses it.

#### How much gain people leave

Poterba and Weisbenner (2001, Table 8) work out from the Survey of Consumer Finances of 1998 that people
were expected to leave $118.9 billion a year, and that $42.8 billion of it, 36%, was gain that had never
been taxed. What goes to a surviving spouse is not in either amount. Both are carried here as shares of
household net worth and grow with it in the Federal Reserve's accounts, which gives $196.2 billion of
gain in 2025.

The number of deaths matters for the reliefs that each person gets. It is 3,384,194 a year: 2.647% of the
households, a rate that sets the death rates by age of the *United States Life Tables, 2022* (NVSR 74-02)
against the net worth of each age group. The count is about 9.5% above the deaths there are, because
wealthy households are older. The same rate says how fast gains leave the stock at death.

The reliefs also depend on how large each estate is. The gains are spread over estates with a Pareto curve
inside the top wealth groups of the Federal Reserve's Distributional Financial Accounts, chosen so that each
group keeps its own total (`CapitalGainsBaseline.decedent_classes`). Below the top tenth no such curve
fits, because it would put the median at twice the one in the Survey of Consumer Finances, so the groups
there keep their averages.

#### What the tax reaches

The reliefs are taken in this order:

| Relief | How it is worked out | Source |
|---|---|---|
| Gifts to charity at death | A share of the estate by its size: 36.2% from $50 million, 12.0% from $20 to $50 million, 6.2% from $10 to $20 million, 4.3% below that, and nothing below the smallest size the IRS prints | IRS *Estate Tax Statistics*, Table 1, filing year 2024 |
| Family businesses that may wait | The share of the gain that is in active businesses (72.3% from $10 million, 0.6% at the bottom), taxed later as they are sold | The same Table 8. Both Treasury proposals offer the choice |
| The home | The gain on it, up to $250,000 a person | 26 U.S.C. §121(b)(1), with the home's share of the gain from Table 8 |
| People take fewer gains when they are taxed | The lasting [response](#capital-gains-realizations-elasticity), divided by the factor in the next section. A death cannot be moved to another year, so the first-year part has no place here | |
| More of the estate goes to charity | Such a gift costs `τ·g` less for each dollar, where `g` is the share of gain, so the share given rises by `(1 − τ·g)^(−1.617)` | Bakija, Gale and Slemrod (2003), NBER working paper 9661, Table 1, the smallest of the paper's own estimates |
| An exemption for each person | After everything above, as both proposals word it | Treasury's FY2022 *Green Book*, pp. 62–63, and FY2025, pp. 80–81 |

The two Treasury proposals also leave out household goods and what goes to a spouse. Nothing is taken off
for those, because Poterba and Weisbenner's amount does not have them in the first place.

Which reliefs a proposal has is read from its own document (`GREEN_BOOK_DEATH_DESIGN_RULE` in
`fiscal_model/validation/core.py`). A Treasury proposal carries the ones its volume states, and one of
CBO's options only those its text describes. CBO describes no choice for family businesses, so
`defer_family_business_gains` is off for its options and for the site's proposal. Gifts to charity, the
home and the two responses belong to any tax of this kind.

#### When a rate changes too

Studies measured how people respond to the tax rate under a law that lets them avoid the tax by waiting
until death. Where a proposal taxes gains at death, waiting only delays the tax, and people hold on less.
The response is then divided by **1.44** (`CapitalGainsPolicy.lock_in_wedge()`), which is worked out from:

| Quantity | Value | Where from |
|---|--:|---|
| Gains sold in a year, `h` | 2.35% of all the gains people hold | the IRS's gains over the unrealized gains in the Federal Reserve's accounts |
| Gains that leave at death, `m` | 2.65% | the death rate above |
| Share that is never taxed, `ω` | 53% | `m/(h+m)` |
| Years until one or the other | 20 | `1/(h+m)` |
| `deferral_discount_rate` | 4% | an assumption |

With `d` for the value today of a dollar in 20 years, selling now costs `τ·(1 − (1−ω)·d)` more than
waiting under today's law, and `τ·(1 − d)` where death is taxed. The factor is the ratio of the two. Gains
that people do not take stay with them, and feed later sales and later deaths (`stock_ratio`).

#### What is not modeled

- **The amount of gain is probably too low.** It is 0.37% of all the gains people hold, where the death
  rate takes 2.65% of them to leave at death each year. Part of the difference is what goes to a spouse,
  and no source was found that says how much. The calculator reads 43.9% under CBO's older option and 55.0%
  under the newer one. The amount is not raised to close that.
- **The number of deaths could be counted in other ways.** Two of them bring the older option closer to
  CBO, and neither was taken for that reason. The count also puts 36,262 households a year above $12.92
  million, where the IRS had 7,194 estate tax returns. A married couple of that wealth usually leaves two
  smaller estates, which explains part of it.
- **People who would sell sooner** once waiting no longer avoided the tax.
- **Paying over 15 years**, which both Treasury proposals allow, and **the deduction of this tax from the
  estate tax**, which they and CBO's older option allow. The second is worth roughly a tenth of the amount.
- **Death rates by wealth.** Every wealth group has the same one.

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
| Four deductions that end after 2028 | 37% for tips, 65% for overtime, 52% for car loans, 56% for older people | Joint Committee on Taxation, [JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/): fiscal 2029 beside 2028 ([how](#the-four-deductions-that-end-after-2028)) |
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
- Methods with a timing of their own: the employer health limit, estates, a new payroll tax on all
  wages, the taxes on companies, tariffs, drugs and IRS money. Their chapters say how.
- An amount that somebody types in. It keeps its years.

**A comparison uses the years of its document.** CBO, the Joint Committee, the Treasury and Penn
Wharton print fiscal years, and so does the Tax Policy Center for the American Family Act. Tax
Foundation prints calendar years, so its rows count whole tax years.

**A check.** CBO's 2024 option to end the deduction for state and local taxes is given year by year.
For fiscal 2025 and 2026 together CBO has $98B and the calculator $116B. After that every year is
within 4%. So the shares hold once a change has settled in, and may bring the first money in too soon.

The plan and what it did to every page and comparison are in
[`planning/lanes/REVIEW_income_tax_timing.md`](../planning/lanes/REVIEW_income_tax_timing.md).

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
window. The conventional score is **-\$513.8B**. The dynamic view gives **-\$636.5B**: lower output
costs \$39.9B of revenue, lower interest rates save \$62.5B on the debt that is there anyway, and
the smaller debt saves \$100.0B of interest.

In the Python library, score the policy and then call `run_dynamic_view(policy, result)`.
`score_policy(dynamic=True)` stops with a message that names the view.
[`planning/ROUTE_TO_9.md`](../planning/ROUTE_TO_9.md) records what an older engine of the library
returned.

The plan, with the ranges written down before the first run, is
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

- **Pages with a change in work.** Twenty-one pages have a law that the calculator can run on its
  [household file](#the-household-file), at the [incomes and on the law of each
  year](#the-families-and-the-law-of-a-year), and for four pages on Social Security taxes it works out
  the tax person by person. A payroll tax is measured on the same base, what is left after income
  tax, and the part that employers pay lowers wages.
- **The two pages that extend the whole 2017 law** take CBO's own number, 0.45% of hours
  ([December 2024](https://cbo.gov/system/files/2024-12/60986-Expiring-Provisions-2017-Tax-Act.pdf),
  slide 11).
- **Only wages count as pay.** A business owner's profit is partly pay for the owner's own work, and
  the calculation leaves that work out. No source for the size of that part is on file.
- **Every other page has no change in work.** That does not say that nobody would work more or
  less. It says that this calculation does not know. State taxes and benefits that shrink with
  income are left out everywhere.

**A check.** CBO prints what the 2025 law does to the tax on one more dollar of pay (2.7 points
less) and to the average tax rate (2.0 points less). Put through this step, with the calculator's
own tax rates before the change, they give 0.60% more hours on average over 2025–2034. CBO has
0.56% (working paper 2026-06, pp. 6 and 7).

**A check on the rates.** The calculator also works out that change itself, on the returns of 2026
behind its scores (`tax_on_pay` in `law_of_2017.py`), from the law as it stood before to the 2025
law. More pay leaves every deduction as it is. Pay is the weight, as at CBO.

| Change in 2026 | CBO | Here |
|---|--:|--:|
| Income tax on one more dollar of pay | 2.7 points less | 3.3 points less |
| Income tax over all income | 2.0 points less | 2.3 points less |

With these two, people would work 0.73% more hours. State income tax may explain part of the first gap. More
pay raises it, and people who itemize can deduct it. Without the 2025 law the cap on that deduction would have
ended after 2025, so the older law gave more back. If state and local taxes rose in step with income, the change
would be 2.6 points. CBO does not say how it treats them. For the second gap no reason was found.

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
[`planning/lanes/REVIEW_who_pays_tables.md`](../planning/lanes/REVIEW_who_pays_tables.md),
[`planning/lanes/REVIEW_distribution_sources.md`](../planning/lanes/REVIEW_distribution_sources.md)
and [`planning/lanes/REVIEW_who_pays_year.md`](../planning/lanes/REVIEW_who_pays_year.md).

1. **Two laws.** A table is the tax bill under the proposal less the bill under
   the law its score starts from. That is today's law of the table's year, except on two
   archived pages. `fiscal_model/distribution_laws.py` says what a proposal changes in it.
   Repealing the SALT cap, for example, compares no cap with the cap in law that
   year ($40,400 in 2026).
2. **One split, with a source.** Every split is one of two kinds. A proposal
   that fits neither has no table, and its page says why.
   - *Published.* Extending the whole 2017 law uses the Treasury's table. The
     version without the SALT cap adds the Joint Committee on Taxation's table for
     ending that cap. A corporate rate change uses the Joint Committee's. These
     pages keep the source's own income groups and link to it. The figures are in
     `fiscal_model/data_files/distribution/` and are read by
     `fiscal_model/published_distributions.py`.
   - *Calculated return by return* on the household file (Census CPS records
     adjusted to IRS totals for 2023), with
     [the incomes and the law of the table's year](#the-families-and-the-law-of-a-year):
     income tax rates, surtaxes, capital gains
     rates, the child credit, the EITC, the deductions for state and local taxes and for
     mortgage interest, [the limit on gifts to charity](#the-limit-on-gifts-to-charity),
     [the four deductions that end after
     2028](#the-four-deductions-that-end-after-2028), and
     [payroll taxes and the investment tax on active owners](#pay-by-income-class).
3. **The score's dollars.** One factor multiplies every group so that the table
   adds up to the score's effect in one year, before any behavioral response. That
   is a tax year where the score is worked out by tax year, and a fiscal year
   elsewhere. Shares do not change. No factor is applied when some groups gain
   while others lose, or when the two totals have opposite signs, and the page
   says so.
4. **The year** is the first one whose effect is at least 90% of the next
   year's. That is the last year of the window for a change still phasing in.
5. **Averages** divide by every family in the group, whether or not it files a return.
   Families, incomes and the cutoffs between groups are those of the table's year. A
   threshold that a bill fixes in dollars is the bill's own.
   One that a page types in the dollars of 2023 rises with income per return, as in its score.
6. **Counts** of who pays more or less appear only where families are counted one
   by one.

Nine published tables test the calculated split
([VALIDATION.md](VALIDATION.md#who-pays)). The dollars are the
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
| `TemporaryDeductionPolicy` | The score's own families: people of 65 and over by their age and income, and the Treasury's claims of 2025 for tips, overtime and car loans. Dependents who file their own return get 1% of the tax cut or less, spread over all groups |
| `TCJAExtensionPolicy` | Whole law: the Treasury's table of January 2025, plus the Joint Committee's of June 2019 where the SALT cap ends. Rates only runs on the household file |
| `TaxExpenditurePolicy` | Household file: another SALT cap, the end of the deduction for state and local taxes or for mortgage interest, and the limit on gifts to charity. No table for any other tax break |
| `CorporateTaxPolicy` | The Joint Committee's table of August 2021 for a 28 percent rate, effect in 2031 |
| `PayrollTaxPolicy` | Household file: the change of the rate on each person's pay, with the file weighted to the [IRS's counts of pay](#pay-by-income-class). For the investment tax on active owners, the profits of S corporations. No table for covering state and local workers |

### Pay by Income Class

A payroll tax is owed on one person's pay, and a table groups families by income. The
household file has both, and from $10,000 of income up its wages are within 4% of the IRS's
in every class. But it has 58% of the IRS's self-employment tax on returns with $10,000 to
$100,000 of income, and 45% more than the IRS on those with $200,000 to $1 million. So for
these tables alone `fiscal_model/pay_by_income.py` weights the file's returns again. In
every class of income up to $1 million the weights change as little as they can until the
class has

- the couples, the other returns and the total income it had before,
- the returns with wages and their wages that the IRS counted for 2023 (Publication 1304,
  [table 1.4](https://www.irs.gov/pub/irs-soi/23in14ar.xls), read from
  [PolicyEngine's public copy](https://github.com/PolicyEngine/policyengine-us-data)),
- the IRS's self-employment tax (table 3.3 of the same report), and
- from $200,000 up, the returns that owe the extra 0.9% for Medicare and the pay it is taken
  from (the same table).

Above $1 million the file's records are made up from IRS counts, and wages are the same part
of every income in a class. There the pay of the returns that owe the extra Medicare tax is
set, by one factor for each class. In the two classes below $10,000 the wages are left out.
Many of them belong to people whose business lost money, and the survey has ten such
returns.

**Pay** is wages, plus what a worker puts into a retirement plan before tax
([CRS IF13363](https://www.everycrsreport.com/reports/IF13363.html), table 2, up to the
limit of $22,500), plus 92.35% of self-employment earnings. Each person owes the change of
the rate on the pay between the limits that the score uses for the table's year. The limits
are carried back to 2023 with the average wage. The tax is then raised to the table's year with
the same wage, and the families' incomes like everybody's.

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
$1,903 billion of pay is above it. Social Security counts 10.9 million wage earners and $2,002
billion, with $304 billion that self-employed people earned. No part of that sets a weight.
[Two published tables](VALIDATION.md#who-pays) are compared with the result.

The plan and its outcome are in
[`planning/lanes/REVIEW_who_pays_payroll.md`](../planning/lanes/REVIEW_who_pays_payroll.md).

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
| The calculator's own "Who pays" table, which counts tax returns | 62% to 63%, from the same table |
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
options are set by hand, each with its reason in the code.
`tests/test_policy_tags_current.py` derives every other
label again on each run and fails when the committed file is out of date. The plan and
its result are in
[`planning/lanes/REVIEW_values_labels.md`](../planning/lanes/REVIEW_values_labels.md).

---

## Microsimulation Engine

`MicroTaxCalculator` (`fiscal_model/microsim/engine.py`) works out the federal income tax of
every return in a file, once under one set of rules and once under another. It is behind the
"Who pays" tables for income tax rates, surtaxes, credits and itemized deductions, the scores of the
child credit and childless earned income credit proposals, the change in work behind the view
with [economic feedback](#work), and most of the overlaps that Build measures. A proposal's page
also shows the total of its table's calculation over ten years, as a second estimate beside the
score.

It calculates:

- ordinary tax brackets, and the lower rates on capital gains and dividends (all dividends
  count as qualified);
- the standard deduction or itemized deductions, whichever is larger, with the SALT cap. The
  standard one has the additions for people of 65 or over and the lower limit for the return of
  somebody else's dependent;
- the alternative minimum tax, with its exemption, phase-out and two rates;
- the child tax credit with its refundable part, and the earned income tax credit;
- the 3.8% net investment income tax.

It leaves out payroll taxes, the $500 credit for other dependents, and the credits for
education, energy and foreign taxes. The deductions for business income, tips, overtime and car
loans are averages that a [file for one year](#the-families-and-the-law-of-a-year) brings along.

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
| `mortgage_interest` | The part that is interest on a home loan |
| `charitable_deductions` | The part that is gifts to charity |
| `deductions_beside` | What a return deducts whether or not it itemizes |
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
- **High incomes** (`microsim/top_tail.py`). The survey has 229 returns with $1 million or more, too
  few to stand for the IRS's. Records made up from the IRS's tables take their place, 200 in each of
  five classes. Their incomes are spread evenly over the class, on a logarithmic scale, and keep its
  average. Each record has the mix of incomes of its class, and the children of one of the survey's
  families with $500,000 or more. Their business income is taken to come from a business that the owner
  works in, so it owes no 3.8% tax on investment income (an assumption).
- **Who files** (`microsim/population.py`). Whoever the law asks for a return files one, and so
  does everybody else with wages who is nobody's dependent. Of the dependents with wages who owe no
  return, 80% file one. That makes 7.5 million returns of dependents, which is the IRS's number, and
  each class of income keeps the part of them that it gets this way (an assumption). Below $25,000
  all this gives fewer returns than the IRS has, so part of the other people with income there file
  too. The weights are then set to the IRS's returns and income of 2023, by class of income and
  filing status (`microsim/soi_calibration.py`). That makes 158.4 million returns. The IRS's 2.2
  million returns without income, most of them with a business loss, are left out.
- **What the income consists of** (`microsim/income_mix.py`,
  [lane record](../planning/lanes/REVIEW_income_mix.md)). People tell the survey too little of their
  pensions, benefits, gains and profits. So in each class below $1 million the same weights also meet
  the IRS's amounts for 2023 of business income, interest, qualified dividends, net gains, pensions and
  taxed Social Security benefits ([table 1.4](https://www.irs.gov/pub/irs-soi/23in14ar.xls)). Wages are
  the rest of each class's income. The number of children in each class stays what it is without this
  step. Otherwise older people with pensions would take the place of families with children.
- **Gains taxed like wages.** The rates of 0%, 15% and 20% don't reach all net gains. From $50,000 of
  income up, the part that they reach is the IRS's for each class (table 3.5), 78% to 89%. The rest is
  gains on things held for a year or less, gains with a limit of 25% or 28% of their own, and gains that
  deductions use up. The calculator taxes it like wages. Below $50,000 the part is that of the class
  above it, which is an assumption.
- **Returns with children** ([lane record](../planning/lanes/REVIEW_children_on_returns.md)). The
  same weights also meet two more numbers of the IRS's Table 3.3 in each class: how many returns
  take a child credit off their tax and how many are paid a part of it. Without them the file had
  4.7 million returns with a refund of the credit below $25,000 of income, and the IRS has 7.4
  million. How many dependents are on a return is a check: it is within 5% of the IRS's count for 2022
  in every class from $25,000 up ([Historic Table 2](https://www.irs.gov/pub/irs-soi/22in55cmcsv.csv)).
- **Workers without children** ([lane record](../planning/lanes/REVIEW_workers_without_children.md)).
  In each class below $25,000 the weights also meet the IRS's number of returns with the earned
  income credit and no child, 6.7 million in all (Table 2.5 for 2023). Without that the file had 5.1
  million. No dollar amount of a credit sets a weight.
- **Who has a number for work** (`microsim/work_numbers.py`,
  [lane record](../planning/lanes/REVIEW_who_can_claim.md)). Both credits ask for a Social
  Security number that is valid for work, and the survey does not ask who has one.
  [George Borjas](https://www.nber.org/papers/w22102.pdf) sorted the people of this same survey who
  are not citizens. He took nine answers as a sign that somebody lives in the country legally, among
  them an arrival before 1980, Medicare or Medicaid, a job with a government, and a spouse who is a
  citizen. The same nine leave 13.8 million people here, and the Pew Research Center counts
  [14.0 million](https://www.pewresearch.org/race-and-ethnicity/2025/08/21/u-s-unauthorized-immigrant-population-reached-a-record-14-million-in-2023/)
  without legal status in 2023. Many of those have a work permit and a number. The file takes 64% to
  have none, which follows from Pew's counts of who asked for asylum or has some other protection.
  No document gives that share, so it is an assumption. A return with somebody who may lack a number
  stands in the file twice, with 64% of its weight as people who have none and 36% as people who do.
  The share matters little, because the weights keep the IRS's number of returns without a number
  either way (next point). With 50% or 80% in its place, the scores of the proposals on the two
  credits move by less than 1%. The marks serve for totals only. Nobody can tell from them whether
  one person in the survey has a number.
- **Returns without a number.** The IRS has its own number for people without a Social Security
  number. The [Taxpayer Advocate](https://taxpayeradvocate.irs.gov/wp-content/uploads/2024/12/ARC24_RR_Research_3.pdf)
  counts 3.8 million returns for 2022 with such a number on them, and on 73% of the returns for 2023
  it was the first filer's. That makes 2.76 million returns whose filer has no number, and the weights
  keep that many. They are 75% of these families in the file. The others file nothing.
- **Families that file nothing** stay in, 22.9 million of them. Of the families without a child there
  are as many as in the survey, counted once for those with somebody of 65 or more and once for the
  others. Families with children stay only as far as CBO's number of children goes, once the children
  on returns are counted.
- **Deductions** (`microsim/salt_imputation.py`). The survey does not ask about them. Each return
  above $15,000 draws its state and local taxes and its other deductions, as shares of income, from
  the distributions behind the [SALT cap](#salt-cap) pages for its income class and filing status.
  The IRS's figures by state count for a part of the spread. Gifts stop at 60% of a return's
  income, the law's limit, and the rest of the class deducts that much more. Mortgage interest is
  a part of the other deductions, drawn the way the score for
  [ending that deduction](#mortgage-interest-deduction) works it out. The few records from $1 million
  up take even steps through the same distributions, so that their total does not depend on luck.
  The class below them does depend on it. One couple there stands for 53,000 returns and drew a state
  tax of 35% of its income, so what that class itemizes for state and local taxes is 19% above the
  IRS's amount. In every other class it is within 5%.

**What it gets right and wrong**, beside the IRS's tables for 2023. None of these sets a weight:

| | Household file | IRS |
|---|--:|--:|
| Returns that itemize, above $15,000 of income | 14.9 million | 14.9 million |
| Mortgage interest they deduct | $174B | $170B |
| Returns with wages | 129.6 million | 128.6 million |
| Returns with taxed Social Security benefits | 26.9 million | 25.7 million |
| Returns with dividends | 30.6 million | 33.7 million |
| Returns with a capital gain | 13.3 million | 15.6 million |
| Returns with a profit from the owner's own business | 12.4 million | 21.4 million |
| Returns with interest | 90.5 million | 55.3 million |
| People of 65 and over on returns | 46.6 million | 44.3 million |

The amount of each kind of income is right in every class, because the weights ask for it. How many
people have it is another matter. Fewer people than at the IRS stand for all the profits. Far more
have interest, and for over half of them it is $100 or less. The number of older people is from the
age boxes on the form ([Publication 4801](https://www.irs.gov/pub/irs-pdf/p4801.pdf)).

**Beside what the IRS paid to families.** The child credit of 2021 went to nearly every family with
a child, whatever the family earned, as some proposals would have it again. It is worked out here
the way the pages work out a proposal, with every family that qualifies taken to claim it, the
number of children that CBO counts for 2021, and the file's incomes of 2023 taken back two years at
one rate, because the [families of a year](#the-families-and-the-law-of-a-year) only go forward. The
credits of 2023 are the ones of the file's own year. In 2021 the law also gave workers without
children a larger earned income credit, which [one
proposal](#the-2021-credit-for-workers-without-children-against-todays) would bring back. It is
worked out like that year's child credit (`validation/household_checks.py`).

| $ billions | Household file | IRS |
|---|--:|--:|
| **Child credit of 2021**, payments in advance included | 216.0 | 211.8 |
| Income under $15,000 | 25.6 | 26.1 |
| $15,000 to $30,000 | 39.7 | 37.7 |
| $30,000 to $50,000 | 40.8 | 41.7 |
| $50,000 to $100,000 | 56.6 | 53.6 |
| $100,000 to $200,000 | 41.8 | 41.0 |
| $200,000 to $250,000 | 5.1 | 4.8 |
| $250,000 and more | 6.5 | 6.9 |
| **Child credit of 2023** | 122.6 | 119.0 |
| Taken off the tax | 89.9 | 84.4 |
| Paid out | 32.7 | 34.5 |
| **Earned income credit of 2023** | 67.1 | 66.3 |
| No children | 2.5 | 2.5 |
| One child | 22.9 | 23.4 |
| Two children | 23.6 | 24.9 |
| Three or more | 18.1 | 15.5 |
| **Earned income credit of 2021 for workers without children** | 14.7 | 12.4 |
| Age 19 to 24 | 4.1 | 3.7 |
| Age 25 to 64 | 8.7 | 7.5 |
| Age 65 and over | 1.8 | 1.2 |

The IRS's figures are its [preliminary data for 2021](https://www.irs.gov/pub/irs-soi/soi-a-inpre-id2303.pdf),
table 1, its Table 3.3 for 2023, and its Table 2.5 as the
[Congressional Research Service](https://www.everycrsreport.com/files/2026-09-14_R43805_98db5efec04e335c27966dc3c98d56cdc45fc1ee.html)
prints it. Those by age are IRS data in table 2A of a
[brief by the Tax Policy Center](https://taxpolicycenter.org/sites/default/files/2024-10/Final_2021_expanded_EITC_brief%20reformatted%2009052024.pdf).
These dollars set no weight. They are not a blind test either, because they were known when the
methods were chosen.

Three things are still off. Families with three children or more get 17% too much of the earned
income credit of 2023, families with one child 2% too little and families with two 5% too little. The
total is close only because these gaps cancel. The credit of 2021 for workers without children comes
out 18% too high, most of all for people of 65 and over. One reason is unemployment pay, which is
income but not earnings and so lowers this credit. The IRS has 15.8 million returns with it for 2021
and 4.7 million for 2023 (Table 1.4), and the file has the incomes of 2023. The file also has 3.8
million children of 17, where CBO counts 4.4 million. A score of a child credit is not touched by that
last one, because it sets each age band to CBO's number.

### Outputs

For each return: tax before credits, the minimum tax, the child credit, the earned income
credit, the net investment income tax, final tax and the effective rate. Final tax is the
higher of regular tax and the minimum tax, less the credits, plus the net investment income
tax. Refundable credits can make it negative.

**The order.** The rates come first, then the minimum tax, then the credits. A change of the
ordinary rates by points moves every bracket above its threshold, and no rate goes below zero. So a
family can save less than the points times its income. Two couples in 2026, with five points less in
every bracket:

- **$400,000 of wages.** Their regular tax falls from $73,468 to $55,078. The minimum tax is
  $67,854 either way, so they save $5,614.
- **$40,000 of wages and two children.** The child credit covers their tax of $780, and what is left
  of it is paid out up to $3,400. They save nothing.

The law has the same order. Credits that are not paid out can't be larger than the tax
([26 U.S.C. 26(a)](https://www.law.cornell.edu/uscode/text/26/26)), and the minimum tax is what a
second calculation asks for above the regular one
([26 U.S.C. 55(a)](https://www.law.cornell.edu/uscode/text/26/55)). A change of the rates on gains is
part of both taxes. A surtax is added at the end, and no credit lowers it. The plan and its outcome
are in
[`planning/lanes/REVIEW_rates_before_credits.md`](../planning/lanes/REVIEW_rates_before_credits.md).

### The Families and the Law of a Year

`fiscal_model/microsim/families_by_year.py` gives the file for one year, and
`fiscal_model/microsim/year_law.py` the calculator. "Who pays", the change in work, the second estimate
and Build's overlaps use both. The scores of the credits for children and for workers use the same
families. The plans and their outcomes are in
[`planning/lanes/REVIEW_families_of_each_year.md`](../planning/lanes/REVIEW_families_of_each_year.md),
[`REVIEW_families_in_credit_scores.md`](../planning/lanes/REVIEW_families_in_credit_scores.md) and
[`REVIEW_who_pays_year.md`](../planning/lanes/REVIEW_who_pays_year.md).

**How many there are.** CBO projects the number of children and adults
([Demographic Projections](https://www.cbo.gov/publication/57059), January 2026) and of tax returns:

| Millions | 2023 | 2026 | 2030 | 2035 |
|---|--:|--:|--:|--:|
| Children under 18 | 73.1 | 71.5 | 68.6 | 65.7 |
| People of 18 to 64 | 201.9 | 205.0 | 205.5 | 208.3 |
| People of 65 and over | 58.0 | 63.3 | 69.3 | 73.7 |
| Tax returns in the file | 158.4 | 167.2 | 172.0 | 177.3 |

- **Children.** A family with children gets a new weight, so that there are as many children under 6, from
  6 to 16 and of 17 as CBO projects.
- **Adults.** Filers and spouses under 65, and those of 65 and over, grow in number as CBO's people of
  that age do. Families without children get their weight for that, one factor where somebody is 65 or more
  and another one where nobody is. A dependent's own return goes with the people under 65, which is an
  assumption.
- **Returns.** The people alone would file 2.4% fewer than CBO projects for 2026 and 3.5% fewer for 2035.
  So more of the families without children file a return, all at one rate, and fewer of them file nothing.
  CBO does not say who the new filers are, so that is an assumption too.

**The incomes** come from the same amounts as [on the returns behind the scores](#the-incomes-of-a-year):
CBO's of the year for each kind of income and for the top 1, 5, 10, 25 and 50% of returns. The table there
has the growth of each kind. The file keeps the distance to the IRS that it has in 2023, when it has 1.4%
fewer returns, 0.8% less in wages and 6.9% more business income. The last one is there because returns with a
loss are left out.

- **One factor for each of the six groups of returns** gives them CBO's shares. It comes on top of the growth
  of the kinds of income that a family has:

| Returns by income | 2026 | 2030 | 2035 |
|---|--:|--:|--:|
| Top 1% | 1.10 | 1.13 | 1.16 |
| The next 4% | 0.99 | 1.00 | 0.98 |
| The next 5% | 1.00 | 0.98 | 0.99 |
| The next 15% | 0.97 | 0.97 | 0.96 |
| The next 25% | 0.96 | 0.94 | 0.94 |
| The other half | 0.94 | 0.92 | 0.92 |

- **It changes gradually from one return to the next.** The table's factors hold in the middle of a group.
  Between two middles the factor moves with the logarithm of a return's rank. If the whole top 1% had one
  factor, nobody would have an income just above the line where that group begins. How incomes grow inside
  the top 1% is an assumption, because CBO projects the share of the whole group alone.
- **Social Security benefits** together grow with what CBO expects them to cost, by 23% to 2026. With more
  older people each of them gets 14% more. A calendar year has three quarters of its fiscal year and one
  quarter of the next. The taxed part of a family's benefits is worked out again from its new income, because
  the law's thresholds don't rise ([26 U.S.C. 86](https://www.law.cornell.edu/uscode/text/26/86)).
- **Unemployment benefits** grow with wages. That is an assumption, and they are a thousandth of all income.

**The deductions** are drawn at the incomes of 2023, the year of the IRS's tables, and grow with the income of
the family's class, as in the [scores](#the-incomes-of-a-year). The deduction for business income is the share
of income that each class and filing status deducted in 2023. It grows with the business income of the class.
The ones for tips, overtime and car loans, which end after 2028, are what people claimed for 2025 in three
bands of income. They are spread over the families with nobody of 65 or more, in proportion to income.

**The law** is today's income tax of the year. CBO's February 2026 projection gives its amounts,
and the IRS's brackets for gains of 2023 rise with prices:

| | 2023 | 2026 | 2030 |
|---|--:|--:|--:|
| Standard deduction, single and joint | $13,850 and $27,700 | $16,100 and $32,200 | $17,600 and $35,200 |
| Cap on state and local taxes | $10,000 | $40,400, less at high incomes | $10,000 |
| Child credit | $2,000 | $2,200 | $2,400 |
| Exemption from the minimum tax, single and joint | $81,300 and $126,500 | $90,100 and $140,200 | $98,500 and $153,200 |
| It shrinks above | $578,150 and $1,156,300 | $500,000 and $1,000,000 | $546,550 and $1,093,100 |
| By | 25 cents a dollar | 50 cents a dollar | 50 cents a dollar |

- **Gifts.** From 2026 people who itemize deduct only the gifts above 0.5% of their income.
  People who don't may deduct up to $1,000, or $2,000 for a couple.
- **The top bracket.** From 2026 it takes back 2/37 of the itemized deductions that reach into it.
- **People of 65 and over.** From 2025 to 2028 each has a deduction of $6,000, less 6 cents for
  each dollar of income above $75,000, or $150,000 for a couple.
- **The minimum tax** allows itemized deductions, but for state and local taxes. It does not allow
  the standard deduction or the one for people of 65 and over.
- **Amounts that the law fixes in dollars** stay where they are. These are the $200,000 and
  $250,000 above which the tax on investment income is owed, and the incomes at which the child
  credit begins to shrink.

**Beside CBO.** The tax before credits includes the minimum tax. No part of this sets an input:

| Year | Tax before credits | CBO | Returns that itemize | CBO |
|---|--:|--:|--:|--:|
| 2023 | $2,269B | $2,275B | 14.9 million | 15.1 million |
| 2026 | $2,780B | $2,754B | 20.1 million | 21.9 million |
| 2030 | $3,337B | $3,299B | 11.6 million | 22.6 million |
| 2035 | $4,120B | $4,034B | 12.4 million | 28.0 million |

CBO expects [itemized deductions to grow faster than incomes](#salt-cap) after 2029, and here they
grow with incomes. For 2023 the tax before credits is also set beside the IRS's, class by class (table
3.3). From $50,000 to $10 million of income it is within 0.6% in every class. It is 1.7% too high above
$10 million and 1% to 5% too high between $15,000 and $50,000.

Taxable income is the other check:

| Year | Gains and dividends in taxable income | CBO | Other taxable income | CBO |
|---|--:|--:|--:|--:|
| 2023 | $1,097B | $1,135B | $10,865B | $10,825B |
| 2026 | $1,725B | $1,845B | $12,536B | $12,400B |
| 2030 | $1,620B | $1,691B | $15,318B | $15,136B |
| 2035 | $1,948B | $2,012B | $18,682B | $18,301B |

**What is off.**

- **The tax of later years** is 0.9% over CBO's in 2026 and 2.1% over it in 2035. The returns behind the
  scores are over it too, by up to 1.1%. No reason was found.
- **The 3.8% tax on investment income** comes to $56 billion for 2023, and the IRS counts $39 billion (table
  3.3). The calculator taxes all gains, interest, dividends and rents. The law leaves out gains from a
  business that its owner runs, and takes off the deductions that belong to the income
  ([26 U.S.C. 1411](https://www.law.cornell.edu/uscode/text/26/1411)).
- **Gains after 2023.** The gains of a family that had some in 2023 grow by the whole amount. In fact more
  families may have some.
- **Round incomes.** People round their pay when the survey asks. Where the limit of an income class falls on
  such a round amount, a small change of the growth moves many families at once. In 2026 a million families
  are just under $30,000, because they said $28,000 for 2023.

### 2025 Parameters Built In

Without a year's law the calculator has the amounts below. The States page uses them. No "Who pays"
table does.

- Brackets: 10%, 12%, 22%, 24%, 32%, 35% and 37%, at the 2025 thresholds
- Standard deduction: $15,000 single and $30,000 joint, the 2025 amounts before the July 2025
  tax law raised them to $15,750 and $31,500
- SALT cap: $10,000 unless the caller sets another
- AMT exemption: $88,100 single and $137,000 joint, phased out at 25 cents per dollar of
  income above $626,350 and $1,252,700
- Child credit: $2,000 per child, up to $1,700 of it refundable, phased out at 5 cents per
  dollar above $200,000 single and $400,000 joint. The July 2025 law made it $2,200
- Earned income credit: the schedule for tax year 2024 ([below](#earned-income-tax-credit))
- Net investment income tax: 3.8% above $200,000 single and $250,000 joint

The credit proposals that are scored family by family take CBO's brackets, standard deductions and
credits for each year instead.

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
- **Tax credits that companies could not use yet.** They hold $124.5B of business credits from
  earlier years (IRS Publication 5108, for 2022). A higher rate would let them use more, which would lower
  the revenue, as CBO's Option 24 of 2018 says. Unused foreign tax credits are about $78B. The IRS tables
  on file cannot price either.

The profits behind these scores are the tax that CBO expects over the rate, so companies that make a
loss and pay nothing are already out of them. CBO's model of investment lowers the *rate* for such companies
(by a factor of 0.85, or 0.80 with nonprofits), and takes the factor out where the base has it already. It is
on file and not applied here (`fiscal_model/data_files/corporate/cbo_loss_firm_haircut.csv`).

### The older method

`CORPORATE_APP_MODE` is `derived`, the method above, and every page and comparison uses it. An older one,
`reported`, prices a rate change on a fixed $1,900B of profits that was fitted to the Treasury's March 2024
figure. It reads no forecast, so it gives the same answer for any ten years. The rule for choosing between
them was fixed before the figures were looked at, and
[the record](../planning/METHODOLOGY_RECORD.md#corporate-tax-the-older-method) has both.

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
| Remove the maximum, FY2027–2036 | −\$2,091.9B | −\$1,893.3B ([Option 49](https://www.cbo.gov/budget-options/62996), December 2026) | 10.5% over |
| 90% maximum, FY2025–2034 | −\$955.8B | −\$727.6B ([Option 62](https://www.cbo.gov/budget-options/60955), December 2024) | 31.4% over |
| Tax above \$250,000, FY2025–2034 | −\$1,552.9B | −\$1,426.8B (Option 62) | 8.8% over |

On the app's window, FY2026–2035, they score −\$2,005.1B, −\$1,024.0B and −\$1,745.8B.

**CBO's first years are half as large.** For removing the maximum CBO has \$54.4B in the first year and the calculator \$104.1B, for the tax above \$250,000 \$35.7B and \$68.0B, and for the 90% maximum \$22.5B and \$47.5B. CBO gives no reason. Its tax of 1% on all wages, which has no maximum, starts more slowly than the calculator's too. A delay of a quarter would fit that tax, and it would bring the other three first years to \$48.5B, \$32.2B and \$20.5B, 9% to 11% below CBO's. No document was found that describes one, and CBO's estimates for one more point of the payroll taxes that exist already come close to nine months, so the calculator has none.

**After the first year the difference grows.** In the second year the calculator is 1% above CBO for removing the maximum, 1% below for the tax above \$250,000 and 18% above for the 90% maximum. In the tenth it is 14%, 13% and 41% above. CBO seems to take a growing part off the new tax. Set against the pay that the calculator takes from CBO's projection, this much of the new tax is left in CBO's amounts and in the calculator's:

| Proposal | CBO, second year | CBO, tenth year | Calculator, second year | Calculator, tenth year |
|---|--:|--:|--:|--:|
| Remove the maximum | 59.5% | 52.4% | 60.3% | 59.7% |
| Tax above \$250,000 | 58.6% | 50.6% | 57.7% | 57.3% |
| 90% maximum | 62.6% | 51.1% | 73.8% | 72.1% |

CBO does not print these parts, and its pages do not say why they would fall. For the 90% maximum CBO also takes later benefits off, which were 2.5% of its estimate in 2018. Setting the calculator's offset to match would be tuning, so it stays as it is.

The plans, with the ranges written down before the first run, are `planning/lanes/REVIEW_pay_above_maximum.md` and `planning/lanes/REVIEW_payroll_arrival.md`.

No ten-year dollar figure of the Social Security Trustees was found for these designs. The actuaries score them
in percent of taxable payroll ([the search](../planning/VALIDATION_RECORD.md#the-two-ocact-payroll-targets-said-out-loud)).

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
| Remove the maximum | 39.9% |
| 90% maximum | 25.6% |
| Rate to 13.4% | 18.3% |
| New state and local workers | 18.2% |
| A 1% tax on all wages that employees owe | 12.1% |

The 90% maximum loses less than the other two because fewer people respond. Without a maximum, and with the tax above \$250,000, everybody who pays owes the new tax on another dollar too. People above the 90% level do not. They owe 55% of that proposal's tax, a fixed amount each, and a dollar moved into benefits saves them none of it.

The rate to 13.4% and the new state and local workers follow the Social Security actuaries' yearly amounts, which already count the Social Security tax that is lost on lower pay. Only income tax and Medicare tax come off those. The actuaries count calendar years. Of the higher rate's tax 78.5% arrives in the same fiscal year, and of the new workers' 75%, because few of them earn more than the maximum.

The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_payroll_offset.md`.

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

**The two older modes** measure from the law before July 2025, under which the exemption would have
fallen in 2026. `derived` reads the number of payers and the tax from the Tax Policy Center's table
T25-0049 (April 2025, `fiscal_model/data_files/amt/tpc_t25_0049_aggregate_amt.csv`). Under that law 0.2
million people pay the tax in 2025 and 7.6 million in 2026, and it raises \$71.6B in 2026 and \$124.2B in
2035. The table has two levels of the exemption. The tax and the payers of any other level are read off
between them, and the average tax is the one over the other. `reported` uses one typed amount a year that
was set to reach a published figure, so it tests nothing. It is still the default for a policy made
without a mode.

The archived page on extending the 2017 law's relief uses `derived` and gives **+\$776.2B**. On the years
of CBO's figure, FY2025–2034, it gives +\$669.1B, 50.7% under CBO's \$1,357.1B. The page scores the relief
alone. CBO counted it inside a full extension of the law, where lower regular rates push more filers into
the AMT. The tax returns behind the pages on the whole law ([TCJA Extension](#tcja-extension)) show what
that adds: over the same years the relief comes to \$414.6B alone and to \$1,219.0B once the lower rates
are in place. The difference is larger than the page's whole gap, because the Tax Policy Center's
projection has more of this tax than those returns have. The comparison stays on the relief alone, because
it is the only test of the page.

**The phase-out is modeled.** The exemption shrinks by 25 cents for each dollar of income above
a threshold, and by 50 cents from 2026 under the July 2025 law. `AMTPolicy` takes
`phase_out_threshold_change`, `new_phase_out_threshold_mfj` or `new_phase_out_rate`, and reads
the amounts in law for each year from `data_files/amt/statutory_amt_parameters.csv`, which
copies them from the IRS's yearly Revenue Procedures.
`create_amt_phase_out_threshold_change` scores a change in the threshold alone, measured from
the law before July 2025. No proposal on the site makes that change.

### Corporate AMT (CAMT)

The Inflation Reduction Act of 2022 set a 15% minimum tax on the book income of corporations that report more than $1 billion of it.

Ending the tax costs what it would have brought in, which `fiscal_model/company_minimum_tax.py` works out ([lane record](../planning/lanes/REVIEW_last_typed_amounts.md)).

- **What is known.** The IRS has counted one year. For 2023 companies reported \$5.4B of this tax (Corporation Income Tax Returns Complete Report, [Table 11](https://www.irs.gov/pub/irs-soi/23co11ccr.xlsx), row 39, on file in `data_files/corporate/minimum_tax_2023.csv`). Some small companies reported it by mistake ([IRS](https://www.irs.gov/forms-pubs/small-corporate-taxpayers-who-reported-corporate-alternative-minimum-tax-for-tax-year-2023)), and neither table says how much of the amount that is. The attached forms in [Publication 5108](https://www.irs.gov/pub/irs-pdf/p5108.pdf) add up to 2% less.
- **Every other year.** The tax stays at the same share of companies' profits, 0.15%, and CBO projects the profits. That the share stays is an assumption. Companies that print an amount in their annual reports paid \$1.09B for 2023, \$1.14B for 2024 and \$0.97B for 2025 ([Ethington, Hoopes and Thornock](https://taxpolicynetwork.org/the-camt-is-still-raising-very-little-revenue/), July 2026). Only seven to nine companies are in these sums, and they show no rise.
- **When it arrives.** Three quarters of a year's tax arrive in the fiscal year with the same number, as for the corporate rate.

The score is **+\$66.3B** over fiscal 2026 to 2035. It leaves out:

- The credit that a company gets later. What it pays can be taken off its regular tax in other years. The IRS has not counted a year with such a credit, and ending the tax costs less for that reason.
- The July 2025 law, which lets companies write off research at once. That lowers their regular tax and can bring more of them under this one.
- Treasury notices of 2025 and 2026, which eased the tax after the year that the IRS counted.

Published estimates are several times as large. The Joint Committee on Taxation expected \$222.2B over FY2022–2031 when the tax was enacted ([JCX-18-22](https://www.jct.gov/getattachment/efcca154-9fc1-4e72-83c0-d78b9e7372eb/x-18-22.pdf)), with \$34.7B in the first year. On the same years the calculator has \$53.9B, 76% less. The Treasury expected about \$250B over 2025–2034 in [September 2024](https://home.treasury.gov/news/press-releases/jy2574). Both were made before these returns had been counted. Tax Foundation puts repeal at +\$360.9B over 2027–2036 ([Option 74](https://taxfoundation.org/tax-reform-guide/option/repeal-the-corporate-alternative-minimum-tax/), July 2026), and its page does not explain the amount.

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

### Who needs a Social Security number

Both credits ask for a Social Security number that is valid for work. People without one can file a return with a number that the IRS gives them. The household calculator follows the rule of each law ([lane record](../planning/lanes/REVIEW_who_can_claim.md)). For the child credit:

| Law or proposal | The child | The parents |
|---|---|---|
| Before 2018 | either number | either number |
| The law of 2017, and the credit of 2021 as it was paid | Social Security number | either number |
| Today, from 2025 | Social Security number | Social Security number of one of them |
| The proposal to restore the 2021 credit | as today | as today |
| American Family Act, Keep Your Pay Act | either number | either number |

That today's two rules would stay with the 2021 credit is an assumption, because the proposal names no bill. A law that only made the credit of 2021 last longer would leave them in place. A child who fails today's rules brings the \$500 credit for other dependents, which is never paid out ([26 U.S.C. 24(h)](https://www.law.cornell.edu/uscode/text/26/24)). The earned income credit asks the filer, the spouse and every child who counts, under every law and proposal here. A worker whose children have no number can get the credit for workers without children.

The survey does not ask who has a number, so the [household file](#the-household-file) works it out. Without the two rules on the child credit, today's credits for children and other dependents would come to \$1,358.8B over the tax years 2026 to 2035. The rule on the child takes off \$7.0B and the one on the parents \$21.2B. Two published estimates are close enough to these rules to compare:

- The House first wrote a stricter rule on the parents, which asked both of them for a number. That comes to \$36.5B here for the tax years 2026 to 2034. The Joint Committee on Taxation has \$39.2B for fiscal 2025 to 2034 ([a copy of JCX-19-25](https://www.pillsburylaw.com/a/web/7VVw9zM1DCepU1u2oabXcV/jcx-19-25.pdf)). No official figure was found for the rule that became law.
- The rule on the child alone comes to \$6.2B over the same tax years. In May 2024 the Joint Committee and CBO expected \$12B from it over ten years ([CRS R48312](https://www.everycrsreport.com/reports/R48312.html)), so the file may have too few children without a number.

**Left out.**

- **A Treasury rule of December 23, 2026** ends refunds of both credits, from tax year 2026, for people who have a number and are neither citizens nor "qualified aliens" ([T.D. 10064](https://www.govinfo.gov/content/pkg/FR-2026-12-23/html/2026-26208.htm)). It takes effect on February 22, 2027, and two suits ask judges to block it. The Treasury puts it at \$0.7B to \$2.6B a year and calls that rough. It would lower the cost of today's credits. The rule does not say what would hold for a new one.
- **Couples with one number.** The earned income credit asks both of a couple. The file has no couple in which only one of the two lacks a number, because marriage to a citizen or a legal resident is one of its nine signs. If it had them, about \$1.0B of the credit of 2023 would not be paid.

### Restoring the 2021 credit, against today's (`current_law` mode)

The 2021 law raised the credit to \$3,000 a child, \$3,600 under six, for one year. The site's proposal restores that for good. `fiscal_model/credits_current_law.py` works out each family's credit under both laws in each year and adds up the differences.

- **Today's credit** comes from CBO's February 2026 tax parameters: \$2,200 a child in 2026 rising to \$2,700 in 2035, the refundable part, the 15% phase-in above \$2,500, and phase-outs from \$200,000 for a single parent and \$400,000 for a couple.
- **The 2021 credit** is fully refundable and covers 17-year-olds, and the extra amount phases out from \$150,000 for a couple, \$112,500 for a head of household and \$75,000 for anybody else. Its amounts are not indexed, as in the 2021 law. Where today's credit is larger, the family keeps today's.
- **The families** are those of the [household file](#the-household-file), whether or not they file a return, because this credit reaches people who do not. Each year has as many children, adults and returns as CBO projects and CBO's amount of each kind of income ([the families of a year](#the-families-and-the-law-of-a-year)). CBO expects 71.5 million children under 18 in 2026 and 65.7 million in 2035. Published estimates put 28% of children in families that earn too little for the full credit. The file has 30% in 2026.
- **Left out**: any change in work, and families who do not claim. In 2026 about 4% of the money goes to families that file no tax return today. A run for 2021 itself comes to 2% more than the IRS paid ([the household file](#the-household-file)). The tax that the credit comes off is the one with the standard deduction. With every deduction of today's law, as in the tables of who pays, less tax would be left for today's credit and the proposal would cost 0.8% more in 2026.

It scores **+\$614.6B** over FY2026–2035. The cost of a tax year falls from \$81.6B in 2026 to \$48.7B in 2035, because today's credit rises with prices and the 2021 amounts do not, and because the number of children falls. About half of each year's credit is paid out in the spring after it, which is the next fiscal year. If families [without a Social Security number](#who-needs-a-social-security-number) could get it, it would cost \$46B more.

[Tax Foundation](https://taxfoundation.org/blog/child-tax-credit-expansion-cost/) has \$553.2B for calendar years 2027 to 2036. Its version leaves out 17-year-olds, and either number will do for the child and the parents. On those terms the calculator has \$558.6B and reads **1.0% over**.

An older comparison, `biden_ctc_2021`, still repeats the \$1,600B estimate from 2021, when the credit was due to fall to \$1,000. No page uses it.

### The American Family Act's monthly credit, against today's

H.R. 2763 and S. 1393 of the 119th Congress would end today's child credit and pay one every month. `fiscal_model/monthly_child_credit.py` holds the terms of the [bill](https://www.govinfo.gov/content/pkg/BILLS-119hr2763ih/html/BILLS-119hr2763ih.htm), and the household calculator (`microsim/engine.py`) works out what each family gets.

- **The amount.** \$300 a month for a child aged 6 to 17, a fifth more for a child under 6, and eight times as much for the month of birth. The \$300 is set for 2025 and rises with the CPI-U, with the increase rounded to \$10. CBO's prices make it \$310 in 2026 and \$380 in 2035. All of it is paid out, whatever the parents earn.
- **Two steps down.** Above \$170,000 for a couple and \$127,500 for a single parent in 2026, a month's credit falls by a twelfth of 5% of the income above the line, until \$166.67 a child is left. Above \$400,000 and \$300,000 it falls at the same rate to nothing. The first pair of lines rises with prices. The second pair and the \$166.67 do not.
- **What it replaces.** Today's child credit ends. The \$500 for every other dependent stays, and 17-year-olds move from that one to the new credit. Nobody keeps today's amount where it is larger, so about 2.2 million families would get less in 2026, by \$282 on average. The bill asks neither the child nor the parents for a Social Security number, so it also pays families that get at most the \$500 today.
- **The families** are the ones that price the 2021 credit. The share of the children under 6 who are born in the year is CBO's too.
- **Left out**: any change in work, families who do not claim, families in Puerto Rico (who would qualify), and the rule that lets a family use its income of one of the two years before.

It scores **+\$1,476.0B** over FY2026–2035. The [Tax Policy Center](https://www.urban.org/research/publication/making-life-more-affordable) has \$1,353.5B. The center takes the bill to be in force since January 2025. On those terms the calculator has \$1,478.5B and reads **9.2% over**.

Today's credit explains little of the gap. The household file has \$1,330.6B of it over the ten years, where CBO projects \$1,345.2B, and with CBO's amount the score would be 8.2% over. One reason that is left is who claims. The calculator pays the credit to every family that qualifies, and in 2026 about 3% of the money goes to families that file no tax return today. The center's brief does not say how many of them it counts. For the credit of 2021, which also reached nearly every family, a run for that year comes to 2% more than the IRS paid.

The table of who pays ranks families by adjusted gross income and gives the top fifth 14% of the money. The center ranks people by a wider measure of income that allows for the size of the family, and gives the top fifth 1%. The same families, ranked by income with Social Security over the square root of the family's size and with equal numbers of people in each fifth, give 40%, 26%, 18%, 14% and 2% from the lowest fifth to the highest, beside the center's 33%, 27%, 22%, 16% and 1%.

### The 2021 credit for workers without children, against today's

The 2021 law also raised the earned income credit for workers without children, for one year. The site's proposal brings that credit back for good, with its dollar amounts raised for prices since 2021 (`create_restore_2021_childless_credit`). The same code compares it with today's credit, family by family in each year.

- **Today's credit** comes from CBO's tax parameters. In 2027 it is at most \$681 there and covers ages 25 to 64. The IRS has since set the most for 2027 at \$685 (Rev. Proc. 2026-35).
- **The restored credit** is at most \$1,883 in 2027, reached at \$12,310 of earnings. It falls once income passes \$14,560 for a single person or \$22,020 for a couple. The rate is 15.3% both ways, twice today's. All three amounts rise with chained CPI after 2027, and ages 19 and over qualify with no upper limit.
- **Students.** The 2021 law left out students under 24 who study at least half time. The survey says who studies full time, and they are left out. Those who study half time are counted.
- **The families** are those of the [household file](#the-household-file), which has as many workers without children who got this credit in 2023 as the IRS counts. Each later year has CBO's number of adults and its amount of each kind of income, as for the child credits.
- **Left out**: any change in work, and people who do not claim. A run for the credit that was paid in 2021 gives \$14.7B, where the IRS paid \$12.4B, so the cost may be too high.

It scores **+\$156.9B** over FY2026–2035. It costs \$16.5B to \$18.1B a tax year, and nine tenths of a year is paid out in the spring after it, so fiscal 2026 has \$1.6B. Over the calendar years 2027 to 2036 it comes to \$174.9B, and [Tax Foundation](https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/) has \$143.2B for the same design, so the calculator reads **22.2% over**. The page does not say how Tax Foundation treats students, and with full-time students under 24 the calculator would give \$207.6B.

An older comparison, `biden_eitc_childless`, is the same credit from tax year 2024, as in the President's budget for 2025. [Penn Wharton's review](https://budgetmodel.wharton.upenn.edu/issues/2024/5/22/president-bidens-fy2025-budget-proposal) of that budget prints its amounts for 2024: at most \$1,749, reached at \$11,430 of earnings and falling from \$13,510 of income. It costs \$170.1B over FY2025–2034, where the Treasury has \$162.6B, 4.6% over. Penn Wharton has \$150B. The White House counted [19 million workers and couples who would gain](https://bidenwhitehouse.archives.gov/omb/briefing-room/2024/03/11/fact-sheet-the-presidents-budget-for-fiscal-year-2025), and the household file has 19 million. No page uses this row.

### Credits worked out family by family

`TaxCreditPolicy` has a `derived` mode. It runs `MicroTaxCalculator` over the families of the
[household file](#the-household-file) twice, under the law and under the proposal, and takes the
difference in the tax that they owe or get back. That takes in the limit on the part of a credit that
only reduces tax, the way the refund builds up with earnings, who [needs a Social Security
number](#who-needs-a-social-security-number), a higher age limit for children, workers
without children, and a change in how many people claim. A policy built without a mode gets `reported`, one
typed amount a year.

**One proposal uses it**: the extension of the 2017 child credit, on an archived page. It takes
CBO's wages per return in 2026, incomes that grow 3% a year after that, and no change in work.
The number of children is the survey's, the same in every year.
With the money in the fiscal year it arrives in, it scores **+$715.9B**, beside the Tax Policy
Center's +$692.8B, 3.3% over. The page covers FY2026–2035, and the published figure FY2025–2034,
with nothing in the first year and half a year in the second. On those years the calculator has
$640.3B, 7.6% under. The credit of 2017 asks for the child's Social Security number and the older
one does not. The $500 credit for other dependents is not in this score.

**The law it is measured from changes.** Before July 2025 the law cut the child credit from $2,000 to
$1,000 after 2025 (P.L. 115-97 §11022(b)). A change that starts in 2025 is therefore set against one year
of the higher credit and nine of the lower one. The 2021 credit made permanent then costs $1,540B over the
ten tax years 2025 to 2034. Of that $1,459B arrives in the ten fiscal years, 8.8% under the $1,600B
published in 2021.

**The survey is downloaded and not kept in the repository.** `scripts/fetch_cps_asec.py` gets the March 2024
public file of the CPS ASEC (`asecpub24csv.zip`, 148,664,101 bytes, SHA-256
`cdb39cdac34bef99dd0940ab28e306f692404c2eea44d85dfd634214872a0a09`), checks it and takes out the files
on people, households and families. `data_builder.py` then writes `tax_microdata_2024.csv`, one row for
each possible return. The same three files always give the same result, byte for byte.

### Earned Income Tax Credit

The credit is worked out family by family, from earnings, income, marital status and the number of children. The table has the schedule for tax year 2024 (Rev. Proc. 2023-34 §2.06), which is the one typed into the household calculator. The "Who pays" tables and the proposal scored against today's law read CBO's amounts for each year instead.

| Children | Phase-in Rate | Max Credit | Phaseout Rate |
|----------|-------------|----------|--------------|
| 0 | 7.65% | $632 | 7.65% |
| 1 | 34.0% | $4,213 | 15.98% |
| 2 | 40.0% | $6,960 | 21.06% |
| 3+ | 45.0% | $7,830 | 21.06% |

`microsim/engine.py` reads this schedule from `credits_core`. It counts the credit's children by the
credit's own rule, under 19, or under 24 and a full-time student (IRC §32(c)(3)), which is wider than the
child credit's under 17.

---

## Tax Expenditures

The `TaxExpenditurePolicy` module (`fiscal_model/tax_expenditures.py`) scores changes to major itemized deductions and exclusions.

### SALT Cap

The 2017 law capped the state and local tax (SALT) deduction at $10,000, and the law of July 2025
raised the cap for five years. `SaltCapBaseline` has the law's own amounts for each year (IRC
§164(b)(6)–(7), as amended by P.L. 119-21, section 70120):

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
2. Every return has the [incomes of the year](#the-incomes-of-a-year). Taxes paid and other
   deductions keep their share of the income of their class.
3. Since 2026 people who itemize deduct only gifts to charity above 0.5% of their income, and
   other people may deduct up to $1,000 of gifts, or $2,000 for a couple. Table 2.1 has the
   share of itemizers who give and what they give, by income class. How unequal the gifts are
   is an assumption: as unequal as the other deductions of the same returns. With gifts a
   quarter less unequal or a third more, the scores on today's law move by about 1% at most.
4. In each year every return takes the larger deduction under that year's law. Its income tax
   is worked out with the deduction for state and local taxes and again without it. The tax
   includes the AMT, the lower rates on gains and dividends, and the limit on itemized
   deductions in the top bracket. Each year's amounts come from CBO's table of tax parameters.

The difference between the two taxes, added up over returns, is what the deduction costs in
that year. **A score is the difference between two such costs,** one for each cap. Today's
deduction costs $46.9B in 2026, and $17.7B in 2030, when the cap is $10,000 again. With no cap
it would cost $119.2B and $141.2B.

**No input was set to reach a published score.** The method was checked against counts and
costs that are not scores of a proposal. Where a row is for fiscal years, 40% of a tax year's cost
counts in the next one, as in the scores:

| Check | Calculator | Published |
|---|---:|---:|
| Returns that itemized in 2017, worked out from 2023 | 47.4 million | 47.1 million (IRS) |
| Their state and local taxes | $617B | $624B (IRS) |
| Returns that would itemize in 2026 if the 2017 law had ended | 56.4 million | 57.8 million (CBO, June 2024) |
| Cost if the 2017 law had ended, fiscal 2026–2028 | $448B | $550B ([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/)) |
| Returns that itemize in 2026 on today's law | 21.0 million | 21.9 million (CBO, February 2026) |
| The same in 2030 | 12.3 million | 22.6 million (the same) |
| What the floor under gifts raises, fiscal 2025–2034 | $62B | $63B ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/), chapter 4) |
| Cost of today's deduction, fiscal 2026–2030 | $228B | $281B ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/)) |
| The same, fiscal 2031–2035 | $94B | $123B ([Treasury](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2027.xlsx)) |

Today's deduction costs 19% less here than on the Joint Committee's list and 24% less than on
the Treasury's. No document was found that says why. The floor under gifts comes out close
because the calculator is 21% above the Joint Committee up to 2029 and 14% below it after that,
when the calculator has fewer people itemizing. The checks and the full list of weak spots are in
[`planning/lanes/REVIEW_salt_method.md`](../planning/lanes/REVIEW_salt_method.md) and
[`planning/lanes/REVIEW_gift_rules.md`](../planning/lanes/REVIEW_gift_rules.md).

**Each score runs on its own document's law, incomes and years**
(`scenarios.SALT_SCORING_BASELINES`):

| Score | Years | Rest of the income tax | Calculator | Published |
|---|---|---|---:|---:|
| End the cap (a page) | FY2026–2035 | today's law | +$1,085.9B | |
| Keep the raised cap after 2029 (a page) | FY2026–2035 | today's law | +$217.7B | none found |
| End the deduction (a page) | FY2026–2035 | today's law | −$301.2B | |
| End the cap (`salt_cap_repeal_current_law`) | calendar 2027–2036 | today's law | +$1,243.1B | +$916.3B ([Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction-cap/)) |
| End the deduction (`salt_deduction_repeal_current_law`) | calendar 2027–2036 | today's law | −$282.9B | −$207.2B ([Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction/)) |
| The cap in the July 2025 law, against none after 2025 (`pl119_21_salt_cap_40k`) | FY2025–2034 | today's law without the two rules on gifts, which that table counts later | −$911.7B | −$946.2B ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/), line 20) |
| End a permanent $10,000 cap (`repeal_salt_cap`) | FY2025–2034 | the 2017 law, kept | +$1,198.7B | +$1,169.0B ([Penn Wharton](https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/lifting-the-salt-cap-budget-effect), Table 3) |
| End the deduction, with no cap after 2025 (`eliminate_salt`) | FY2025–2034 | the 2017 law, ended | −$1,672.8B | −$1,621.0B ([CBO](https://www.cbo.gov/budget-options/60939), Option 49) |

The two on today's law are **35.7% and 36.6% over** Tax Foundation's. No document was found that
explains either gap. For ending the deduction the calculator lies between two published
figures: the Committee for a Responsible Federal Budget has $350B over ten years
([Budget Offsets Bank](https://www.crfb.org/Offsets), December 2026), taken from the Joint
Committee's list of what the deduction costs. The other three are 3.7% under, 2.5% over and
3.2% over.

**What the scores leave out.**

- *Responses.* States might raise taxes once people can deduct more of them, which would raise
  the cost. CBO describes this and gives no size, so none is counted.
- *Itemizers after 2029.* CBO expects itemized deductions to grow faster than incomes once the
  cap falls. On its amounts, ending the cap would cost about 5% more, and keeping the raised one
  or ending the deduction would come to about 19% more.
- *Taxes that businesses pay for their owners.* That is a way around the cap, and the 2023
  tables don't show it. For lifting the cap it is right to leave them out, because they are
  deducted already. The page on ending the deduction takes it that businesses could still
  deduct them, and it counts nobody who would move more taxes there, so it may be too high.
  The comparison with CBO's option goes the other way. On that law nobody needs the detour,
  so the deduction that it ends would be larger than the one counted here.

The household calculation behind the "Who pays" table is on
[the incomes and the law of the year](#the-families-and-the-law-of-a-year) it shows, the cap of
that year included. On the page about ending the deduction the second law allows none of it.

The module scores four changes: ending the cap, keeping the $40,000 cap after 2029, the cap
now in law against no cap, and ending the deduction. It has no other cap level.

*The mortgage record's `annual_cost_no_limit` is read by no score, on purpose.* It is $100.3B a
year, what Treasury expected the deduction to cost over FY2018–2027 on the law before the 2017 act
([FY2019 tables](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2019.pdf), Table 1).
That whole law had a smaller standard deduction and no SALT cap, so many more people itemized. The
limit on loan size alone is worth about $4B a year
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

- **The cost** is [CBO's projection](https://www.cbo.gov/publication/62539) of the whole exclusion, income
  and payroll tax together (July 2026, Table A-1), times the part that is income tax on the
  [Treasury's list](https://home.treasury.gov/policy-issues/tax-policy/tax-expenditures) of December 2026
  (line 128 and note 5). That part is 61% in FY2026 and 63% in FY2035, and the cost goes from $289.5B to
  $492.5B. The Treasury's two amounts together are within 4% of CBO's in every year.
- **Why not the Joint Committee's list.** It has $255.1B for FY2026 and $327.3B for FY2030, which is 12% to
  14% less. It measures a tax break against the next best treatment that a taxpayer could claim, and its
  example is this exclusion: without it, people could deduct the premiums as medical expenses
  ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), p. 11). Under a limit most of the
  exclusion stays. That few people could deduct the part above the limit, because only costs above 7.5% of
  income count, is an assumption.
- **The share** comes from a lognormal curve for each kind of plan, fixed by the median and
  the 75th percentile that CBO states ($15,200 and $37,500 for the second). Premiums grow
  5% a year, faster than the limits, so the share goes from 20.4% in 2030 to 28.0% in 2035.
  CBO's volume of 2022 gives a check: by 2032, 29% of premiums were to be below its limits at the median
  and 50% below those at the 75th percentile. The curves have 26% and 52%.
- **Left out**: contributions to health savings and flexible spending accounts, which CBO
  counts toward the limits, and the payroll tax on wages that replace coverage. Both make the
  score too small. Workers who would lose job-based coverage and get subsidized insurance are
  left out too, which works the other way.

It scores **−$604.3B** over FY2026–2035, all of it from FY2030 on. Beside CBO's three volumes, each
on the projection and the premiums of its time:

| CBO's option | Limits for one person and a family | Years | CBO | Here |
|---|---|---|--:|--:|
| [December 2026](https://www.cbo.gov/budget-options/62988), Option 41 | $12,000 and $29,100 from 2030 | FY2027–2036 | −$825.7B | −$756.6B, 8.4% under |
| [December 2024](https://www.cbo.gov/publication/60557), Option 56 | $10,000 and $24,400 from 2028 | FY2025–2034 | −$697.0B | −$701.8B, 0.7% over |
| [December 2022](https://www.cbo.gov/budget-options/58627), Option 6 | $8,900 and $21,600 from 2026 | FY2023–2032 | −$651.4B | −$556.0B, 14.6% under |

The first is a real-policy check, because CBO's figure had been read before the method was built. The other
two are option checks. Both take the split between the two taxes from the Treasury's list of November 2024,
which rests on the law of that time.

CBO also priced limits on both taxes. CBO's whole exclusion times the same shares gives 1% less than CBO's
revenue for the limits at the median in the volume of 2026, 8% more in the one of 2024 and 8% less in the one
of 2022. For the limits at the 75th percentile it gives 7% less, 6% more and 13% less. This side check
counts in no average.

`TaxExpenditurePolicy` keeps the old proposal, a $50,000 cap with a typed amount of $31.2B a year and an
assumed response of 20%, for one tuned comparison. Its own premium data gives $54.1B over ten years for
that cap. No page uses it.

### Mortgage Interest Deduction

Ending the deduction raises what it costs in each year.
`fiscal_model/mortgage_interest.py` works that out on the tax returns behind the scores for
state and local taxes, where mortgage interest is one of the other deductions:

1. **Who has a mortgage.** The IRS says how many itemizers in each class of income deduct
   mortgage interest. In 2023 it was 82% between $100,000 and $200,000 and 46% above
   $10 million. Every group of itemizers in a class gets that chance.
2. **How much interest they pay.** Each class has one lognormal curve, cut off at the return's own
   other deductions. Its middle is the one that gives the interest the IRS counted in the class,
   $169.5B in all classes together. Its spread is 0.75, from the Census Bureau's [American Housing
   Survey for
   2023](https://www.census.gov/programs-surveys/ahs/data/2023/ahs-2023-public-use-file--puf-/ahs-2023-national-public-use-file--puf-.html)
   (`scripts/build_homeowner_interest.py`).
3. **Later years.** Interest keeps its share of the income of its class. That is an assumption.
4. **The change.** Each group pays the year's tax with its interest and without it. A return
   takes the standard deduction once that is the larger one. Gifts count as in the scores of the
   [SALT cap](#salt-cap).

From the sum comes off the 14.5% that Poterba and Sinai (NBER working paper 14253) find is
lost when homeowners sell other assets to pay down their mortgages.

**No input was set to reach a published figure.** The calculator's costs in this table are
before that response:

| Check | Calculator | Published |
|---|---:|---:|
| Cost, fiscal 2026–2029, with the higher cap on state and local taxes | $161B | $215B ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/)) |
| Cost, fiscal 2030, when that cap is $10,000 again | $35.7B | $37.5B (the same) |
| Returns that deduct mortgage interest in 2026 | 16.3 million | 17.8 million (the same) |
| Cost if the 2017 law had ended, fiscal 2026–2028 | $217B | $332B ([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/)) |
| What a limit of $10,000 of interest raises, as a share of ending the deduction | 63% | 74% ([CRS](https://www.everycrsreport.com/reports/IF13190.html)) |
| The same for a limit of $20,000 | 35% | 48% (the same) |

So the calculator is too low when many people itemize. In 2026 8% fewer people deduct
mortgage interest than the Joint Committee counts, and each of them saves a fifth less. No
document was found that says why.

**The page on ending the deduction has −$301.3B over FY2026–2035.** On the years of Tax Foundation's
[estimate](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-home-mortgage-interest-deduction/),
calendar 2027–2036, the calculator has −$316.2B, 14.0% under its −$367.9B. The Congressional
Research Service has [−$495B](https://www.everycrsreport.com/reports/IF13190.html) for fiscal
2026–2035. On the law before July 2025 the calculator is close: with the 2017 law extended it has
−$315.5B for those years, and Yale's Budget Lab has
[−$323B](https://budgetlab.yale.edu/research/mortgage-interest-deduction-options-reform). So most of
what is not explained lies in the years when the cap on state and local taxes is higher. The
calculator is a quarter under the Joint Committee's cost for 2026 to 2029 and 5% under it for
2030.

**Beside a change to the deduction for state and local taxes** this one is worth more or less,
because that change decides how many people itemize. Build works out the score again under the
other cap. Ending both deductions raises 20% less than the two pages add up to
(`package_interactions.py`).

The score leaves out two rules. The $750,000 limit on the loan does not rise with prices, so
it will hold back more interest every year. Since 2026 premiums for mortgage insurance count
as interest. The checks, the ranges written down before the first run and four runs with other
assumptions are in
[`planning/lanes/REVIEW_mortgage_deduction.md`](../planning/lanes/REVIEW_mortgage_deduction.md).

### The Limit on Gifts to Charity

The page limits what a deducted dollar of gifts to charity may save in income tax to 28 cents.
`fiscal_model/charitable_gifts.py` works it out on the tax returns of the [SALT cap](#salt-cap), with
[the incomes of each year](#the-incomes-of-a-year) and that year's law:

1. **Who gives, and how much.** IRS Table 2.1 has the itemizers of each income class who deducted gifts in
   2023, and what they deducted. That share of a class's itemizers gives. Their gifts are the same part of
   their other deductions as in the class: 40% from $200,000 to $500,000 of income, 46% up to $1 million,
   and 54% to 72% above that.
2. **The law's ceiling.** Nobody deducts gifts of more than 60% of their income (26 U.S.C. 170(b)(1)(G)).
   The curve that spreads the deductions would give some of the highest incomes more. What lies above the
   ceiling goes to the other itemizers of the same group, in proportion, so that their number and the total of
   their deductions stay the IRS's.
3. **What a gift saves.** Gifts come off after all other deductions, and since 2026 only the part above 0.5%
   of income counts. What a dollar of them saves includes the AMT, the lower rates on gains and the limit in
   the top bracket.
4. **The limit** counts each dollar for itself, as the President's budgets for fiscal 2010 to 2017 proposed for all
   itemized deductions. A dollar that saves more than 28 cents pays the difference. One that saves less gives
   nothing back. A return takes the standard deduction where that is cheaper then.
5. **People give less.** At the limit the last dollar given costs 72 cents. Today it costs most of the people who
   would pay more 65 or 68. Giving falls by 0.5% for each percent that it gets dearer. Each dollar that is not given
   is taxed at the 28 cents that it would have saved. One under the floor would have saved nothing, and no return
   pays more than it would with the standard deduction.

In 2026 the limit takes $9.1B from 2.3 million returns, and the gifts that are no longer made add 20% to that.
60% of a tax year's amount counts in its own fiscal year and 40% in the next, as for other itemized deductions. Over fiscal
2026 to 2035 the score is −$122.6B. A second calculation that draws every return at random agrees with the first
one within 1% (`tests/test_charitable_gifts.py`).

**Beside a change to the deduction for state and local taxes** the limit raises less, and Build works it out again
under the other cap, as it does for mortgage interest. Without any cap it raises 11% less, mostly because more of
the people it reaches then pay the minimum tax, where a dollar saves 26 or 28 cents. Without that deduction it
raises 3% less, because fewer people itemize.

No document was found that prints a score of this limit for gifts alone. The gifts themselves can be checked against the Joint
Committee's list of tax breaks, which sets nothing here:

| What the deduction for gifts saves | Calculator | [JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/) |
|---|---:|---:|
| Everybody who itemizes, fiscal 2026–2030 | $350.8B | $406.7B, with people who take the standard deduction |
| Income of $1 million and more, 2026 | $41.1B | $42.8B |
| $500,000 to $1 million, 2026 | $7.0B | $8.7B |

The Joint Committee measures income more widely, so its classes hold more people.

**Assumptions and limits:**

- Gifts are the same part of everybody's list within a class of income. No table was found of how unequal they
  are. If gifts had nothing to do with the rest of a list, the limit would raise about 6% more.
- Everybody in a class has the class's share of capital gains. Somebody who lives on gains alone saves 20 cents on a
  dollar of gifts and would pay nothing more. The score may be too high by what they give.
- The response of 0.5 is the middle value in CRS R40518. With its low and high values, 0.1 and 0.79, the
  score would be −$106.4B and −$134.2B.
- The deduction of up to $1,000 for people who don't itemize stays as it is. Giving more in the year before the
  limit, and the lower limits on gifts of shares and to private foundations, are left out.
- The ceiling of 60% also cuts the lists of people who give nothing. Without that, ending all itemized deductions
  would raise 0.9% more. The floor under gifts is an average of a group of returns, which adds 0.1% to the limit.

The ranges written down before the first run, the outcome and the checks are in
[`planning/lanes/REVIEW_gift_limit.md`](../planning/lanes/REVIEW_gift_limit.md).

### All Itemized Deductions Together

`fiscal_model/itemized_deductions.py` works out two changes to every itemized deduction at once, on
the same tax returns, with [the ceiling on gifts](#the-limit-on-gifts-to-charity). No page uses it. It is there for two option checks, both versions of
[option 40](https://www.cbo.gov/budget-options/62987) in CBO's volume of December 2026:

1. **An end to itemized deductions.** Whoever itemizes takes the standard deduction instead.
2. **A limit of 22% on what they are worth.** What a return's deductions save is its tax without any
   deduction less its tax today. Whatever is above 22% of the deductions is taken away. A return can
   still take the standard deduction, which has no such limit, if that is cheaper then.

The limit counts the deductions together, because CBO describes one on their total value. Homeowners respond as
in the section on [mortgage interest](#mortgage-interest-deduction). Nothing is counted for state and local taxes
or for gifts. The first scores, −$1,183.1B and −$397.0B, were committed before CBO's amounts were opened. Since
then the incomes of each year and the ceiling on gifts have changed them:

| Fiscal 2027–2036 | Calculator | CBO | Gap |
|---|---:|---:|---:|
| End itemized deductions | −$1,362.3B | −$1,242.1B | 9.7% larger |
| Limit what they are worth to 22% | −$471.1B | −$711.2B | 33.8% smaller |

No document was found that explains the second gap. The limit takes most from people with the
highest incomes, and what they deduct comes from the IRS's table for 2023 and keeps its share of their income. Penn Wharton's estimates of [two such limits](https://budgetmodel.wharton.upenn.edu/blog/BE2025-1/)
are also about a third above the calculator's, and its table for the one of 24% puts the difference in the top 5%
of incomes. For [a limit of
28%](https://taxfoundation.org/tax-reform-guide/option/tighten-the-limitation-on-itemized-deductions/)
Tax Foundation has $169.0B over calendar 2027 to 2036, 26% below the calculator's $227.7B.

CBO projects that itemized deductions grow faster than incomes, and here they grow with those of each class. With
CBO's amounts the first score would be −$2,012.4B and the second −$642.4B. The designs, the ranges
written down first and what was looked at afterward are in
[`planning/lanes/REVIEW_end_two_deductions.md`](../planning/lanes/REVIEW_end_two_deductions.md),
sections 9 to 11.

### The Four Deductions That End after 2028

Four deductions of the July 2025 law are in force for 2025 to 2028. `fiscal_model/temporary_deductions.py`
prices keeping each of them. It adds up the families of [each year](#the-families-and-the-law-of-a-year), with
that year's incomes and law: a family's tax without the deduction less its tax with it, credits included. The
law's own amounts stay in dollars, so its income limits take more away as incomes rise:

| Deduction | At most | It shrinks above, single and joint | For each $1,000 |
|---|--:|--:|--:|
| Tips ([26 U.S.C. 224](https://www.law.cornell.edu/uscode/text/26/224)) | $25,000 | $150,000 and $300,000 | $100 |
| The extra half of overtime pay ([225](https://www.law.cornell.edu/uscode/text/26/225)) | $12,500, or $25,000 for a couple | $150,000 and $300,000 | $100 |
| People of 65 and over ([151(d)(5)(C)](https://www.law.cornell.edu/uscode/text/26/151)) | $6,000 each | $75,000 and $150,000 | $60 |
| Interest on a loan for a new car ([163(h)(4)](https://www.law.cornell.edu/uscode/text/26/163)) | $10,000 | $100,000 and $200,000 | $200, and a part of $1,000 counts in full |

The first three need a Social Security number.

- **People of 65 and over** get what the law allows. For 2025 that is $249.7 billion on the household file. The
  Treasury counted $262.5 billion, 5.1% more, so the cost of every year is raised by 5.1%. Most of the difference is
  in the number of returns: 33.6 million on the file, and 35 million in the Treasury's count.
- **Tips, overtime and car loans** are not in the survey behind the file. It gets the claims for 2025 that
  [the Treasury counted](https://home.treasury.gov/news/press-releases/sb0553) in three bands of income:

| Claims for 2025 | Returns | On average | Below $100,000 | $100,000 to $200,000 | Above |
|---|--:|--:|--:|--:|--:|
| Tips | 7.5 million | $7,000 | 90% | 9% | 1% |
| Overtime | 29.0 million | $3,100 | 75% | 21% | 4% |
| Car loans | 1.4 million | $1,800 | 62% | 36% | 2% |

- **Who claims tips and overtime inside a band** goes by the pay of each earner. The Census Bureau's
  [monthly survey](https://www2.census.gov/programs-surveys/cps/datasets/2025/basic/) asked 109,588 employees about
  their pay in the eleven months of 2025 that have one. Ranked by weekly pay, they are cut into 20 groups of the same
  size (`data_files/deductions/tips_overtime_by_pay_2025.csv`). An earner in the household file gets the figures of the
  group that has the same place by pay.
  - *Tips.* For each of 68 occupations the Treasury printed the share of employees who reported tips for 2023, and
    their tips over their wages ([Table A](https://www.federalregister.gov/documents/2025/09/22/2025-18278/) of a
    proposed rule). With the survey's pay by occupation that makes 9% of the lowest-paid twentieth of employees and
    0.1% of the highest-paid one. The profit of a person's own business counts as pay and is taken to be the filer's.
  - *Overtime.* The chance goes with the share of people who are paid by the hour and worked more than 40 hours in the
    week of the survey: 0.4% of the lowest-paid twentieth, 12% at about $1,200 a week, 4% of the highest-paid. The size
    is half the hourly wage for the hours above 40. Farm workers are left out, because federal law does not give them
    overtime pay, and so are people with a salary.
  - In each band one number brings the claims to the Treasury's count. One number for all amounts brings the average
    to the Treasury's, after the law's limits. No claim is larger than the pay or the law allows.
- **Assumptions in that.** People with the same pay have the same chance. Low pay for a year counts the same whether it
  comes from few hours or from few weeks. Everybody who gets overtime pay gets it in the same share of weeks. Read in
  other ways, the survey gives a cost from 5% lower to 10% higher for tips and from 1% lower to 4% higher for overtime.
- **People who owe no income tax** claim as often as others with the same pay. In 2025, 47% of the claims for tips are
  on returns without taxable income, and 6% of those for overtime. The Budget Lab at Yale found that
  [37% of people in jobs with tips](https://budgetlab.yale.edu/news/240624/no-tax-tips-act-background-tipped-workers) owed
  none for 2022, before credits. The Treasury counted 7.5 million claims for tips, where the survey has 3.9 million people with
  tips in an average month, so few people can have left the deduction out. If only returns with taxable income had
  claimed, tips would cost 26% more and overtime 1% more.
- **Two checks that set nothing.** In the survey the extra half of overtime pay comes to $83.5 billion for 2025, where
  the Treasury's claims make $89.9 billion. 10.2 million people had some in an average week, which is 35% of the claims.
  Tips come to $52.5 billion, the same as the Treasury's claims, although people with a business of their own are not in
  the survey's figure.
- **Who has a car loan inside a band** is an assumption: every return has the same chance, and every claim the same size.
- **Later years.** The same returns claim. Tips and overtime grow with the wages that CBO projects. Interest on car
  loans builds up, because only loans made after 2024 count. Each year brings as many new loans as 2025, each
  larger by the rise in consumer prices, which is an assumption too. A loan is paid off over 66.6 months, the average
  of finance companies in September 2026 ([G.20](https://www.federalreserve.gov/releases/g20/current/)), at 7.54%,
  the rate of commercial banks in August 2026 ([G.19](https://www.federalreserve.gov/releases/g19/current/)).
- **Timing.** Part of a tax year's money moves in the next fiscal year: 63% for tips, 35% for overtime and 48% for car
  loans. That follows from how the Joint Committee's estimate of the law ends
  ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/)). Fiscal 2029 has only the late part of tax year
  2028. Fiscal 2028 has the rest of it and the late part of 2027, which was smaller by the growth of the claims. The
  committee prints no line for older people, who get the 44% of the three together.
- **No response.** Pay that is relabeled as tips or overtime is left out, and it would raise the cost.

No input is set to reach a published score. Beside them:

| $ billions | Calculator | CBO, August 2025 | Calculator | Tax Foundation, December 2026 |
|---|--:|--:|--:|--:|
| Years | fiscal 2025–2034 | | calendar 2029–2036 | |
| Tips | 34.8 | 52 | 54.7 | 62.2 |
| Overtime | 104.3 | 137 | 153.8 | 179.9 |
| People of 65 and over | 154.7 | 129 | 221.7 | 172.0 |
| Car loans | 10.6 | 66 | 15.2 | 33.8 |

The figures are [CBO's](https://www.cbo.gov/publication/61466) and
[Tax Foundation's](https://taxfoundation.org/blog/obbba-tax-cuts-expiring-2028/). The cost for older people is also
26% above the [Tax Policy Center's](https://taxpolicycenter.org/taxvox/extending-senior-deduction-costly-support-higher-income-older-adults)
$167 billion for fiscal 2027 to 2036. In both the calculator and Tax Foundation's estimate it hardly changes from year
to year, so the gap is one of level. I found no reason for it. CBO also projects what the four together take off
incomes until 2028, $432 billion in 2026. The calculator has 2% to 3% less in each of the four years.

The plans with their ranges, outcomes and checks are
[`planning/lanes/REVIEW_temporary_deductions.md`](../planning/lanes/REVIEW_temporary_deductions.md) and, for who claims tips
and overtime, [`planning/lanes/REVIEW_who_claims_tips_and_overtime.md`](../planning/lanes/REVIEW_who_claims_tips_and_overtime.md).

### Step-Up Basis

The site's proposal is a tax on gains at death. See [Step-Up Basis at Death](#step-up-basis-at-death) in the Behavioral Response section.

### The Module's Yearly Amounts

The module's yearly amounts were typed in and credited to a 2024 JCT list without a table
or a page. Checked in December 2026 against that list ([JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/),
Table 1, fiscal 2024), most do not match it:

| Expenditure | Module | JCT, fiscal 2024 |
|-------------|-------:|-----------------:|
| 401(k) and other defined contribution plans | $251B | $212.0B |
| Employer health insurance | $250B | $218.1B |
| Lower rates on capital gains and dividends | $225B | $236.8B |
| Defined benefit pensions | $122B | $135.9B |
| Charitable contributions | $70B | $66.9B |
| Gains untaxed at death | $50B | $62.1B |
| IRAs, traditional and Roth | $27B | $30.9B |
| Mortgage interest | $25B | $24.8B |
| State and local taxes, with the $10,000 cap | $25B | $21.7B |
| Like-kind exchanges | $7B | $10.9B |

No page and no option check reads one of these amounts. The old cap on employer health insurance, worked
out again without its own typed amount, still starts from the one for that exclusion.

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

This proposal repeats a published score. CBO and JCT print what keeping the larger credits for good would
have added to the deficit in each fiscal year from 2026 to 2035 (publication 61734, Table 1, in
`fiscal_model/data_files/ptc/cbo_larger_credits_extension.csv`), and the page takes those ten amounts,
**+$349.8B** in all. After 2035 the last one grows as the two offices project today's credits to grow,
which is an assumption. The scorecard row is grouped with the tuned ones, and its match says nothing
about accuracy.

Working the cost out would test nothing either. Nine tenths of it is for people who would sign up
because of the larger credits (publication 60437, Table 3). How many they are, and what credit they would
get, comes only from CBO and JCT's estimate of this same policy.

Both offices assumed that the larger credits would not lapse. They ended on December 31, 2025, so a law
passed now would cost nothing in fiscal 2026, and its first years could cost less while people come back.

### Ending the credits

The score starts from what CBO and the Joint Committee expect the credits to cost on today's law in each
year, the spending and the lower taxes together (publication 51298, Table 2, in
`fiscal_model/data_files/ptc/cbo_premium_tax_credit_baseline.csv`). The projections of June 2024 and of
February 2026 are on file, and a run on any other one stops with an error.

Not all of that would be saved, because people who lose the credit move to other coverage or to none. CBO
priced those moves, for an extension of the larger credits, in its letter of 24 June 2024 (publication
60437). Each line of the letter is divided by the number of people it goes with:

| What changes | For each person and year |
|---|--:|
| Tax on pay, when somebody takes a job's coverage and more of the pay is untaxed premiums | $2,971 |
| Medicaid and CHIP | $4,200 |
| The Basic Health Program, state waivers and other spending | $58 |
| Somebody without coverage | $0 |

Those amounts are applied to the people who hold a credit in CBO's projection (publication 51298, Table 1):
13.4M in 2026 and 11.06M on average over FY2026–2035. The resulting share is 12.32%, which is what the moves
take off the saving. In the letter it is 19.3%. The credits are larger here, $8,671 a person on average
against the $5,370 of the people whom the extension would have added. Given the letter's own numbers of
people, the same amounts give back its $79 billion.

Ending the credits comes to **−$840.8B** over FY2026–2035. No CBO score of ending the credits on their own was
found. The closest is a line in
[CBO's July 2017 estimate](https://www.cbo.gov/system/files/115th-congress-2017-2018/costestimate/52939-hr1628amendment.pdf)
of a bill to repeal much of the act, −$530B over FY2017–2026.

Two things are known and left as they are, and both would make the saving larger. CBO's line on a job's
coverage is mostly about people above 400% of the poverty level, who have had no credit since 2025. And the
law ties the money for the Basic Health Program to the credit (42 U.S.C. §18051(d)(3)), so a repeal would
end it.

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
2. **Later years** have the [incomes of the year](#the-incomes-of-a-year). The number of children grows
   with CBO's population.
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
| Lower tax rates | $1,971B | $2,159B | $2,329B |
| Larger child tax credit | $643B | $735B | $738B |
| Higher AMT exemption | $1,219B | $1,357B | $1,569B |
| Larger standard deduction | $1,046B | $1,251B | $1,140B |
| Limits on itemized deductions, SALT cap included | -$1,005B | -$1,244B | -$1,265B |
| No personal exemptions | -$1,832B | -$1,718B | -$2,134B |
| Business income deduction | $730B | $684B | $851B |
| Larger estate and gift exemption | $130B | $167B | $158B |
| **Total** | **$2,903B** | **$3,391B** | **$3,386B** |

The first column runs on CBO's projection of February 2024, which the published amounts used, and
the last one on January 2025. The published amounts are from the Congressional Research Service
([R48286](https://www.congress.gov/crs_external_products/R/PDF/R48286/R48286.6.pdf), Table 1).
CBO's own total of $3,423B covers $32B of smaller provisions that the Service does not list. Parts
may not add to the totals because of rounding.

**Why the total is lower than CBO's.** A search for an error found none, and two other sources
point to the smaller figure. The Budget Lab at Yale also works from tax returns, and its income-tax
parts for fiscal 2028 to 2032 add up to $1,585B
([April 2024](https://budgetlab.yale.edu/research/full-extension-conventional-revenue-score)), where
this method has $1,625B. And CBO's tables of the two laws have the tax after credits rise from
$2,333B in 2025, under the 2017 law, to $2,717B in 2026, under the older one. Less a year of
growth, that is $280B to $290B, where this method has $299B. No document found so far explains why
the official estimate is higher.

**What is weak or left out.**

- The older minimum tax comes to $59B for 2026 here and to $76B in CBO's projection of January
  2025. Of what this tax adds back to income, the method has the standard deduction, personal
  exemptions, state and local taxes and work costs, and nothing else.
- The limit on the losses of business owners is left out, and so are the smaller changes to the
  deductions for mortgages, casualty losses, moving costs and gifts.
- Nobody turns pay or a company's profits into business income to get the deduction for it.
- The $4.6 trillion usually quoted for this law also counts $605B of interest on the added debt,
  which no other score here includes, and $550B of business provisions, which the proposal does
  not extend.

### SALT cap

`keep_salt_cap=True` keeps the law's $10,000 limit. `keep_salt_cap=False` adds a last step that
takes the limit off the extended law. It comes to $1,351B over FY2026-2035, for a total of $4,737B.
CRFB's published figure for the same package and years is $5.1 trillion.

### The 2025 law's own lines

Seven comparisons with the Joint Committee's table on the 2025 law (JCX-35-25) use the same method
with that law's amounts (`validation/law_of_2025_lines.py`): a larger deduction and child credit, a
deduction for older people, an exemption from the minimum tax that high incomes lose sooner and faster,
and an estate tax exemption of $15 million. The table does not say how
its lines were stacked. Their sizes show that the larger exemption from the minimum tax was counted
right after the rates, as in the estimate of 2024, so the comparisons count it there. That was
settled after a first run in the order in which the table lists them, when the deduction came out
37% too low and the exemptions 25%.

The relief from the minimum tax comes to $1,393.0B in that order, 2.2% over the Committee's $1,362.8B.
Alone it would come to $449.2B. Between CBO's projections of February 2024 and January 2025 the 2017
law's relief grows by 12.1% on these returns. The two official estimates, one on each projection, are
0.4% apart, and the reason is not known.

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

## Carbon Tax

Two pages put a tax on the carbon dioxide (CO2) that comes from burning fuel, $50 and $25 a metric
ton from January 2026, rising by 5% a year. `fiscal_model/carbon_tax.py` follows the model that CBO
published in December 2026
([Carbon Price Model](https://github.com/US-CBO/carbon-price-model), described in
[Working Paper 2021-16](https://www.cbo.gov/publication/57580)). It is a version of its own, written
from CBO's documents and code ([lane record](../planning/lanes/REVIEW_carbon_tax.md)). For the sample
policy that comes with CBO's model it gives $992.3B over ten years, and CBO has $992.2B.

### The CO2 without the tax

| Group | CO2 in 2026 | CO2 in 2035 | Price of the energy behind a ton in 2026 |
|---|--:|--:|--:|
| Electric power | 1,426 | 970 | $227 |
| Transportation | 1,755 | 1,644 | $344 |
| Homes, offices and industry | 1,411 | 1,453 | $170 |
| All three | 4,592 | 4,067 | |

CO2 is in million metric tons and prices are in dollars of 2025. Each group starts from the count of
its emissions in 2024 and grows as the Energy Information Administration (EIA) projects in its Annual
Energy Outlook of April 2026. The calculator takes EIA's case "Alternative Electricity and
Transportation", which leaves out the limits on power plants, cars and trucks that were repealed or
eased in 2026. `scripts/build_energy_inputs.py` writes the tables in `data_files/energy/` from EIA's
spreadsheets and CBO's input file.

### What the tax does to it

- **The price.** Companies deduct the tax from their income, which takes about 19% off it. In dollars
  of 2025, like the prices above, $50 a ton is $48.67 in 2026. What is left of that raises the price
  of the energy by 17% for electric power, 11% for transportation and 23% for the third group.
- **The response.** The CO2 that is left is (1 + the rise in price) to the power of a sensitivity. CBO
  has an equation for the sensitivity of each group, drawn from a study of 2018 with more than a dozen
  models of the energy system. It grows with the years since the start. For the $50 tax it goes from
  -1.58 in the first year to -3.72 in the tenth for electric power, from -0.31 to -0.33 for
  transportation, and from -0.22 to -0.38 for the third group.
- **The result.** With $50 a ton 9.5% less CO2 comes out in 2026 and 15.7% less in 2035. With $25 it
  is 5.2% and 9.0%. Most of the fall is in electric power, which has 54% of its CO2 left in 2035 with
  the higher tax. Transportation has 96%.

CBO's notes say that for a tax of $50 that rises by 2% a year on top of inflation the equation brings in
about 6% too much after ten years. It is used as it is.

### The money

The tax of a calendar year is its rate times the CO2 that is left. Of it 78% counts in the same fiscal
year and the rest in the next. The share is the Joint Committee on Taxation's for two taxes on coal. Each
was an increase that ran for exactly one calendar year, 2020 ([JCX-54R-19](https://www.jct.gov/publications/2019/jcx-54r-19/),
p. 4) and 2021 ([JCX-24-20](https://www.jct.gov/publications/2020/jcx-24-20/), p. 4). With a tax like that nothing
but the calendar sets the two fiscal years apart. Together the two raise $309 million, and $240 million of
it in the first fiscal year (`data_files/energy/fuel_taxes_of_one_year.csv`). Alone they give 75% and 81%. The
committee's estimate for the tax on crude oil that began in January 2023 points to 75%
([JCX-18-22](https://www.jct.gov/publications/2022/jcx-18-22/), p. 3). With 65% in the same year the $50 tax
would raise $1,663.9B, and with all of it $1,734.6B.

CBO and the Joint Committee on Taxation count a tax like this after what it takes from income and
payroll taxes. The percentages are the ones under the tariff pages, 24.7% for the tax of 2026 and
24.1% for the one of 2035.

| FY2026–2035, $ billions | $50 a ton | $25 a ton |
|---|--:|--:|
| The tax on the CO2 there would be without it | 2,594.9 | 1,297.5 |
| Less CO2 | -360.8 | -101.4 |
| Lower income and payroll taxes | -544.7 | -291.6 |
| **What the tax raises** | **1,689.5** | **904.5** |
| The same, with economic feedback | 2,227.4 | 1,190.9 |

### How far from the published figures

- **CBO's option of December 2024**, $25 or $15 a ton from 2025. Its three designs that the calculator
  can score come out 4.3% to 5.3% above CBO's figures. They run on the emissions that CBO projected in
  November 2024, on EIA's prices of March 2023 and on the Joint Committee's percentages of March 2024.
- **CBO's options of December 2018, 2020 and 2022**, $25 a ton. They run on EIA's emissions and prices of
  February 2018, January 2020 and March 2023, and on the inflation and the percentages for other
  taxes that CBO and the Joint Committee had then. The one of 2018 comes out 6.7% below CBO's figure, the
  one of 2020 3.6% above and the two of 2022 13% above.
- **CBO's option of December 2026**, $25 a ton from 2027: 5.5% above. The emissions, the prices and the
  equations are CBO's own here, so this tests the timing and the share for other taxes and little else.
- **Tax Foundation's estimate of 2019**, $50 a ton from 2020: 6.1% below. It starts from more CO2, lets
  it fall by a fixed share, and takes more off for other taxes. Its tax also applies at the border.

All of CBO's options count what its tax reaches besides CO2 from energy. For the older ones these amounts
are those of 2024 in every year, which is an assumption.

Over ten years CBO's amounts since 2020 are 26% to 34% under the tax on the CO2 that is left, and the
calculator takes 23% to 26% off. CBO also counts what higher prices add to benefits and to the
government's own purchases in its option of 2024. No document was found that gives the parts. In 2018 CBO
expected a smaller response, 11% less CO2 after ten years where the calculator has 16%. CBO's first
fiscal year brings in 64% to 67% of the second in the options of 2018 to 2024, and the calculator's 75% to
79%. No document was found that says why. No input is set because of these gaps.

### What the score leaves out

- Other greenhouse gases, CO2 from making cement and other materials, and fuel for ships and planes that
  leave the country.
- Any use of the money, such as payments to households, and a duty at the border.
- What higher prices add to benefits and to the government's purchases.
- Who pays. There is no table by income yet.

---

## The Clean-Energy Credits of 2022

Five pages are about the tax credits for clean energy in the Inflation Reduction Act of 2022. Three are archived and
rest on the law before July 2025: ending all of the credits, ending the ones for vehicles, and keeping the credits for
five more years after 2032. Two are live and rest on today's law: ending the eight credits that are left, and a smaller
step that halves the ones for clean electricity and running nuclear plants and ends two others. All five are scored in
`fiscal_model/climate.py` from what the Treasury says each credit costs.

### The Treasury's list

The Treasury prints what every tax break costs in each fiscal year. Its
[list for fiscal year 2026](https://home.treasury.gov/policy-issues/tax-policy/tax-expenditures), which came out in
November 2024, rests on the law of July 31, 2024 and covers 2024 to 2034. It is the last list that has the
credits as the 2022 law wrote them. For each credit it gives the tax that companies and people do not pay, and
the payments to owners who owe no tax. A score counts all three.

Fourteen of its lines are credits or deductions that the 2022 law created, extended or changed.
`scripts/build_clean_energy_credits.py` reads them from the Treasury's spreadsheet, checks their names, their
ten-year totals and their parts, and writes `data_files/energy/clean_energy_credits.csv`. Together they cost
$1,156.9B over fiscal 2025 to 2034, and $330.9B of that is payments.
[Tax Foundation](https://taxfoundation.org/testimony/inflation-reduction-act-ira-green-energy-tax-credits/)
quotes the same two sums from the list, rounded.

The two live pages rest on the Treasury's
[list for fiscal year 2028](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2028.pdf) of December 2026.
It has the same lines on today's law and covers 2026 to 2036.

The list has one line for vehicles, and its text names only the credit for new ones. The calculator reads the
line as the credits for new, used and commercial vehicles together, which is an assumption. Nine tenths of the
unpaid tax in the line is companies' tax. In fiscal 2032 the line has $41.6B, and the Joint Committee on
Taxation's three lines for the law of July 2025 have $41.9B.

### Ending the credits

A credit that nobody can claim costs nothing, so a year's saving is what the list says the credit costs. Plants
that already run lose their credit too. Three rules come on top:

- *The first fiscal year.* It has three quarters of the tax that companies and people who own a business save,
  because both pay three quarters of a year's tax in the fiscal year of the same number (26 U.S.C. 6655 and
  6654), and three quarters of the line for vehicles. Where a credit ends, the list takes both parts down
  together. What people claim for their homes and what owners without tax are paid comes with the return, a
  fiscal year later. People's part of the credit for clean fuel does too, as the list shows it.
- *Fiscal 2035, on the archived pages.* The older list ends with 2034, and 2035 takes the same amounts. This is an
  assumption. It matters for vehicles, whose line has -$15.7B in 2034. With nothing in 2035 for vehicles, ending these credits would save
  $182.0B, ending all of them $1,144.0B, and keeping them would cost $216.7B.
- *Responses.* None is counted, because a credit that is gone costs nothing however much is built.

### Keeping them after 2032

The 2022 law ends six of the fourteen with 2032: the ones for vehicles, charging stations, new homes, existing
homes, running nuclear plants and what factories make. A seventh, for solar panels and the like on homes, falls
from 30% of their cost to 26% in 2033 and 22% in 2034, and then ends. From fiscal 2033 on, keeping such a credit
costs what its line has lost since fiscal 2032. For the two that people claim on their own returns the count
starts from 2033. So the extension costs nothing before 2033.

The credit for what factories make shrinks before it ends, to 75% of its full size in 2030, 50% in 2031 and 25%
in 2032 (26 U.S.C. 45X(b)(3)). It is kept at what it costs in fiscal 2032, $19.3B. At the $29.5B of fiscal 2029,
before the steps, keeping it would cost $30.5B more by 2035.

The credits for electricity run on until power plants give off a quarter of the CO2 of 2022. The ones for hydrogen
and stored carbon go to plants whose building starts before 2033, and are then paid for 10 and 12 years. For these
the extension adds nothing by 2035.

| FY2026–2035, $ billions | Ending them saves | Keeping them costs |
|---|--:|--:|
| Electricity, by output and by investment | 474.1 | 0.0 |
| Factories | 173.1 | 42.6 |
| Vehicles | 166.3 | 154.5 |
| Hydrogen | 122.5 | 0.0 |
| Homes and commercial buildings | 68.5 | 8.6 |
| Running nuclear plants | 54.3 | 20.9 |
| Stored carbon | 48.0 | 0.0 |
| Clean fuel and charging stations | 21.7 | 5.9 |
| **All of them** | **1,128.4** | **232.4** |
| The same, with economic feedback | 1,520.8 | 282.0 |

The amounts are rounded, so the lines do not add up exactly.

Ending the credits for vehicles alone saves $166.3B, or $248.7B with economic feedback. The line for vehicles turns
negative in fiscal 2034. A company has to take the credit off the price of the vehicle before it writes that price
off (26 U.S.C. 30D(f)(1) and 45W(d)(1)), so it deducts less and pays more tax in later years. That is why keeping
these credits costs so much, and why ending them gives some money back from fiscal 2034 on.

### Ending what is left

The July 2025 law closed six of the fourteen lines: vehicles, charging stations, new homes, existing homes, solar
panels and the like on homes, and commercial buildings. Eight credits can still be earned in 2027, some of them only for
plants whose building starts by a certain date. One live page ends all eight from January 1, 2027. The other one takes
the step in Tax Foundation's
[Option 75](https://taxfoundation.org/tax-reform-guide/option/reform-green-energy-tax-credits/) of July 2026. It halves
the credits for clean electricity and running nuclear plants and ends the ones for clean fuel and stored carbon.

The deduction for commercial buildings is not one of the eight. Buildings begun by June 30, 2026 can still get it. The list
has $0.4B for it in fiscal 2027 and $0.2B in 2028, and it brings money in from 2030, because those buildings are written off
by less. The pages leave it out.

Both follow the rules above. Fiscal 2026 saves nothing, fiscal 2027 is the first year, and every later year has the whole
amount. The newer list goes to fiscal 2036, so no year on the pages repeats another. Three points are choices:

- *Plants and factories that already run* lose their credit too. The list has one amount for each credit and does not
  say how much of it goes to them. Ending the credits for new projects alone would save far less. The two lines for
  electricity also hold the older credits (26 U.S.C. 45 and 48) for plants whose building began before 2025. On the Joint
  Committee on Taxation's list those are $49.7B of $67.5B over fiscal 2027 to 2030.
- *Half of the whole cost.* Tax Foundation's step also ends the extra credit for plants in certain places and the rules on
  wages. The list has no amount for either, so one half stands for all of it.
- *Companies' money.* The view with economic feedback counts both pages as money of companies, of which 29 cents on the
  dollar are spent, as on the pages about taxes on companies. Build ranks the smaller step for the same reason with the
  share of a tax on companies that the top fifth bears (71%), and not with its share of households' energy credits (60%).

| FY2026–2035, $ billions | Ending all eight saves | The smaller step saves |
|---|--:|--:|
| Electricity, by output and by investment | 132.2 | 66.1 |
| Factories | 80.4 | 0.0 |
| Clean fuel | 39.8 | 39.8 |
| Running nuclear plants | 13.7 | 6.9 |
| Stored carbon and hydrogen | 7.8 | 6.6 |
| **All of them** | **273.9** | **119.4** |
| The same, with economic feedback | 379.7 | 167.0 |

The amounts are rounded, so the lines do not add up exactly.

The Joint Committee on Taxation has
[a list of its own](https://www.jct.gov/publications/2026/jcx-56-26/), and no score rests on it. For seven of the eight
credits it has $145.8B over fiscal 2027 to 2030. The Treasury has $167.6B, and $198.4B with the payments to owners who owe
no tax. The Joint Committee says for two of the credits, hydrogen and clean fuel, that it counts such payments. It leaves out
the eighth, for what factories invest, as too small. By credit the two lists are further apart. For electricity by output the
Treasury has $55.0B without payments and the Joint Committee $31.9B, and for stored carbon $0.9B and $11.5B.

### How far from the published figures

- **Tax Foundation, 2026**, the smaller step over the calendar years 2027 to 2036: $123.7B. The calculator has $124.4B.
  This comparison counts the credits of ten tax years. So it also has what arrives in fiscal 2037: a quarter of the tax that
  companies and owners of businesses save for 2036, and that year's payments. The list ends with fiscal 2036, so the payments
  repeat that year's.
- **Tax Foundation, 2025**, ending all of the credits over fiscal 2025 to 2034: $851.0B. The calculator has
  $1,120.6B, or 32% more, from the same list. Tax Foundation's model takes something off for people who change what
  they do and for other taxes. In its estimate plants that already run keep their credit for the electricity
  they make, which takes up to ten years to run out. About half of the gap is in that one credit.
- **The Joint Committee on Taxation, July 2025**, ending the three credits for vehicles: $189.8B over the same
  years. The calculator has $182.0B, or 4% less.
- No published score of keeping the credits after 2032 was found, or of ending all that is left.

### What the scores leave out

- Without the credits companies would build less, deduct less and pay more tax.
- Credits from before. A company that earned credits before they end and could not use them yet can still use them
  later. The lists do not say how much that is, and it counts as saved.
- Today's law, on the archived pages. The Treasury's list of December 2026 puts what the same fourteen lines still cost at
  $364B over fiscal 2026 to 2035.
- Who pays. There is no table by income.
- Who spends the money, on the archived pages. There the view with economic feedback counts the credits like
  benefits, of which 70 cents on the dollar are spent, although companies get most of this money.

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
    ├── MicroTaxCalculator (federal)        # The household calculator, on today's law of 2025
    └── StateTaxDatabase → StateTaxProfile  # 2025 rates, brackets, deductions, exemptions
compute_salt_lift                           # Federal cost of ending the SALT cap in one state
```

### State Tax Calculation

```
State taxable income = federal AGI − the larger of the state's standard deduction
                                     and its personal exemption
State tax            = one flat rate, or the state's brackets for the filing status,
                       plus Ohio's fixed $342, minus California's exemption credit
```

The rates, brackets, deductions and exemptions are those of tax year 2025. They come from Tax
Foundation's [tables for 2025](https://taxfoundation.org/data/all/state/state-income-tax-rates/)
and [2026](https://taxfoundation.org/data/all/state/state-income-tax-rates-2026/), and for two
states from the source itself: the
[Ohio Revised Code](https://codes.ohio.gov/ohio-revised-code/section-5747.02/9-30-2025) and
California's [Franchise Tax Board](https://www.ftb.ca.gov/about-ftb/newsroom/tax-news/2025/10.html).
Other credits, add-backs and rules are left out. One of them is New York's, which makes many
high earners pay their top rate on all of their taxable income. Texas and Florida have no income
tax. Median household incomes are the Census Bureau's
[for 2025](https://www2.census.gov/library/publications/2026/demo/acsbr-028.pdf).

The rate curves on the site's States page are for one single filer with wages only and no
children, at incomes from $10,000 to $1 million.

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
- **The old app.** The Streamlit app's State tab shows the same calculation under the $10,000
  limit alone.

---

## Overlapping Generations Model

`OLGModel` (`fiscal_model/models/olg/`) is an Auerbach-Kotlikoff model of 55 age groups,
from 21 to 75. People work until 65, save for retirement and leave no bequests. The model
finds the long-run economy under a change in taxes or benefits, the path to it over 75
years, and what each generation gains or loses. The site's Generations page, `POST /olg` and
the older app use it. It is separate from the ten-year scores.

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
checks in [VALIDATION.md](VALIDATION.md#option-checks).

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

**The household calculation is tested against nine published tables**, six from
the Joint Committee on Taxation and one each from the Tax Policy Center, the
Treasury and the Penn Wharton Budget Model. The average gap is 0.5 share points for
the 2017 law's rates, 1.4 for its child credit, 2.6 for the 2021 payments and credits,
**3.9 for ending the SALT cap**, 0.7 for ending the SALT deduction, 0.7 for ending the one
for mortgage interest, 0.9 for ending the one for gifts, 0.7 for today's payroll taxes, and
**3.4 for a higher Social Security maximum**. For the SALT cap the calculator gives returns of $1 million
and over 39.5% of the tax cut, and the Joint Committee gives them 52.2%. The full
tables are in
[VALIDATION.md](VALIDATION.md#who-pays), and
`python scripts/distribution_tests.py` prints them.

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

### Points of CBO's Practice to Know

- **A provision that ends costs less.** CBO put the Build Back Better Act, as the House passed it, at
  $0.2 trillion of added deficits over 2022–2031, and a version with its temporary provisions made
  permanent at $3.0 trillion ([December 2021](https://www.cbo.gov/publication/57673)).
- **Money can move between years.** CBO's table for the House's tax bill of January 2024 (H.R. 7024)
  adds $117.5B to the deficit of 2024 and $0.4B over 2024–2033
  ([publication 59916](https://www.cbo.gov/publication/59916)).
- **An authorization is not yet spending.** CBO's estimate of an authorization bill counts direct
  spending and revenues, and shows separately what depends on later appropriations. The Senate's
  defense authorization for 2025 (S. 4638) authorized $923.0B. CBO counted $0.2B of direct spending in
  2025 and $13.2B over 2025–2034, mainly from a loan program
  ([October 2024](https://www.cbo.gov/publication/60830)).
- **Some savings come from delaying a rule that is already on the books.** The rule that would have
  changed how drug rebates work in Medicare was delayed three times, and each delay counted as savings:
  $50.8B in the 2021 infrastructure law, $20.9B in the Bipartisan Safer Communities Act and $122.2B in
  the 2022 act ([KFF](https://www.kff.org/medicare/explaining-the-prescription-drug-provisions-in-the-inflation-reduction-act/)).
- **The tax that IRS money brings in stays outside the official total.** CBO's
  [September 2022 estimate](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf)
  of the 2022 law prints $180.4B of extra tax as a memorandum line, on $79.6B of spending.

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

[VALIDATION.md](VALIDATION.md) sets every score that has a published counterpart beside it, with its
source, its years, both figures and the gap. A script writes its tables. The comparisons come in kinds
that answer different questions and are never averaged together, so there is no single accuracy figure
for the calculator, and a document that states one is wrong.

The long chapter that stood here is in
[the record](../planning/VALIDATION_RECORD.md#from-docsmethodologymd-the-chapter-on-validation).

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
| Capital gains elasticity, lasting | 0.72 at a 22% tax rate | U.S. Treasury, as reported in CRS R41364 (2026), Table 1 |
| Capital gains elasticity, first year only | 1.20 at a 22% tax rate, on top of the lasting one | An assumption, with its size from Dowd, McClelland and Muthitacharoen (2015) ([why](#capital-gains-realizations-elasticity)) |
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
