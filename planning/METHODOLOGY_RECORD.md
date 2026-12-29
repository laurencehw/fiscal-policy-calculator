# The record of the methods

> **A record, not the current plan.** What is open now is in [ROADMAP.md](ROADMAP.md).

These chapters and paragraphs of `docs/METHODOLOGY.md` were rewritten on December 28, 2026, to say only
what the calculator does today. The old text is here word for word, with the links adjusted to this
folder. It tells how each method came to be: what it replaced, what was tried and not taken, and what each
step did to the scores. Every figure is of the day it was written, so nothing below is current and nothing
below is updated.

- The methods of today are in [`docs/METHODOLOGY.md`](../docs/METHODOLOGY.md).
- The older text on validation is in [VALIDATION_RECORD.md](VALIDATION_RECORD.md).
- Most changes since December 22, 2026 have a plan of their own in [`lanes/`](lanes/).

## Key Principles, the second

2. **10-Year Budget Window**: the app scores **FY2026–FY2035**, the first ten years of the CBO February 2026 baseline — `fiscal_model.baseline.APP_DEFAULT_START_YEAR`, which every app surface and the public API route through. Which projection that is, and so which ten years, is one setting in `fiscal_model/edition.py` ([what happens when CBO publishes a new one](../docs/BASELINE_ROLLOVER.md)). The **validation suite keeps its own window**, `DEFAULT_VALIDATION_START_YEAR = 2025`, because most published estimates it is compared with cover FY2025–FY2034, JCT's window for the P.L. 119-21 line items among them (see [VALIDATION.md](../docs/VALIDATION.md), “Scoring window”). A row whose document covers other years should be run on those years, and most are. Seventeen still are not, so every row records the ten years it was run on (`ScorecardEntry.scored_window`) and the projection it started from (`scored_baseline`), and the pages name both where they differ. A row keeps its projection when CBO publishes a new one. The library defaults (`FiscalPolicyScorer`, `Policy.start_year`) stay at 2025 for the same reason. Inputs are **tax-year** (calendar-year) SOI aggregates and outputs are fiscal-year totals. The last step of a score counts the money in the fiscal years it arrives in ([When the Money Arrives](../docs/METHODOLOGY.md#when-the-money-arrives))

## The baseline is CBO's own table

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

## The Income Above a Threshold, last paragraph

**What this replaced.** Until December 2026 the calculator chose returns by their adjusted gross
income, set their taxable income against the threshold, took out a fixed share for gains and dividends,
and let the rest grow at the one rate of all taxable income. The IRS's returns of 2023 have $1,605B of
ordinary income above $400,000 where that way counted $1,479B, and the income of the top brackets grows
faster than the total. The score of a 39.6% rate went from −$432.8B to −$513.5B
([plan and outcome](lanes/REVIEW_income_above_threshold.md)).

## The Base of a Surtax, in Three Parts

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
them out ([above](../docs/METHODOLOGY.md#the-income-above-a-threshold)). A surtax on all income does reach them,
and they are in its base. This switch says which of the two a change is.

The default is shared. `DEFAULT_ORDINARY_INCOME_BASE` in
`fiscal_model/policies_core.py` is `True`, and the `TaxPolicy` class, the older app's
Tailor, the API (and through it the website's Tailor), Build and Ask all read it. A
test fails if one of them types its own. For a surtax on all income, set
`ordinary_income_base=False`. `IncomeSurtaxPolicy`, the class for a surtax with several
steps or a later start, has it off. A comparison row says `CBOScore.agi_inclusive_base=True`,
the older app has a checkbox, and the website's Tailor has no such switch. People
answer a surtax in two ways, one for gains and one for other income
([Surtaxes on All Income](../docs/METHODOLOGY.md#surtaxes-on-all-income)). Until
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
([above](../docs/METHODOLOGY.md#the-income-above-a-threshold)).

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

## Behavioral Response, two sentences and a note

Until December 2026 everybody responded like people at the top, and one more point on every rate lost 8.6%.

The formula itself replaced a flat `w = 0.5` in an earlier lane
([SSG](lanes/SSG_bracket_behavioural_offset.md)).

*(This line carried a leading minus until the 2026-09 docs sync. `TaxPolicy.estimate_behavioral_offset` returns `static_effect * self.taxable_income_elasticity * self.behavioral_erosion_weight()`, a signed value with the static effect's own sign, so the minus was a transcription error. Reading it as written is the defect PR #119's sweep found in seven modules.)*

## The sign contract every module must follow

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

## ETI Values in the Literature, one sentence

Until December 2026 this table credited 0.25 to CBO and to the Joint Committee without
a document.

## Capital Gains: Realizations Elasticity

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
[`planning/MODELING_IMPROVEMENT.md`](MODELING_IMPROVEMENT.md). The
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

**What the rate channel does not do.** 5.80% is a net-worth CAGR carried forward,
not a realizations projection: CBO's
own baseline returns realizations toward a historical share of GDP, and tax year
2023 is a trough ($1,283.6B in 2022, $943.4B in 2023, $1,368.1B in 2024). The
level anchor is probably low and the growth possibly high, in opposite
directions, and neither is corrected.

## Step-Up Basis at Death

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

## When the Money Arrives, last paragraph

Until December 2026 a score counted a whole tax year in the fiscal year of the same number. The
[lane record](lanes/REVIEW_income_tax_timing.md) lists what the change did to every page
and every comparison.

## Dynamic Scoring, one paragraph

Until December 2026 the dynamic view was a small set of formulas set to resemble the Federal
Reserve's FRB/US model (`FRBUSAdapterLite`). Most of its numbers had no source, nobody worked
more or less in it, and higher interest rates cost nothing on the debt that was there anyway
(`ERR-2026-045`). The rest of this chapter describes the calculation that replaced it. The plan,
with the ranges written down before the first run, is
[`planning/lanes/REVIEW_economic_feedback.md`](lanes/REVIEW_economic_feedback.md).

## "Who pays" on the payroll tax pages, last paragraph

Until December 28, 2026 the tables took wages to be 70% of income in every class and an average
return to be one earner. That put 73% of the tax from ending the maximum on returns above $1
million, where this puts 44%
([plan and outcome](lanes/REVIEW_who_pays_payroll.md), `ERR-2026-048`).

## Corporate Tax: The older method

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

## Payroll Tax: the pay above the maximum and the first year

Until December 28, 2026 Social Security's table alone set the pay above the maximum. The self-employed were missing, and the spread of pay stayed as it was in 2025, so there was 11% less pay to tax in 2026 and 16% less in 2036. The three comparisons were closer then, at 6.1% under, 5.9% under and 13.0% over, because too little pay to tax made up for part of what CBO takes off. The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_pay_above_maximum.md`.

The rule for the first year had changed earlier that day. Until then the first fiscal year took nine months of the tax, and each later one took the calendar year of its own number whole. That made the three scores 3% to 4% larger. The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_payroll_arrival.md`.

## Changes to the maximum, one paragraph

**What these replaced.** Until 2026-11-19 (the donut) and 2026-12-23 (the other two), each score was a typed annual equal to its target divided by ten: \$270B, \$320B and \$80B a year. They reproduced the targets exactly, and two of the targets were credited to the Social Security Trustees, who publish no ten-year dollar figure for either design. The actuaries score them in percent of taxable payroll. The search is in [the record](VALIDATION_RECORD.md#the-two-ocact-payroll-targets-said-out-loud), and the lanes are `planning/lanes/B3_ss_donut_mechanism.md` and `planning/lanes/REVIEW_social_security_cap.md`.

## What a payroll tax costs in other taxes, last paragraph

Until December 28, 2026 one rate, 31%, stood for everybody and every year, and people responded to a tax that their next dollar does not owe. That took 31.2% off every change to the maximum. The plan, with the ranges written down before the first run, is `planning/lanes/REVIEW_payroll_offset.md`.

## The investment tax on active owners' profits, last paragraph

Until December 2026 the page repeated $25.0B in every year, from JCT's November 2021
estimate for the Build Back Better Act.

## Individual AMT: the two older modes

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

## Tax Credits: the derived path — per-unit over CPS ASEC tax units (Wave 3, lane L3)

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
page. It runs on the families of the [household file](../docs/METHODOLOGY.md#the-household-file), with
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

## Earned Income Tax Credit, last paragraph

`microsim/engine.py` reads this schedule from `credits_core` rather than
duplicating it. Two defects closed with that change: the engine had applied a
single 21.06% phaseout rate to *every* child count, and carried a stale vintage
of the maxima. A third is arithmetically larger — the engine counted the EITC's
**qualifying children** with the CTC's under-17 column, where IRC §32(c)(3)
counts children under 19, or under 24 and a full-time student. On the rebuilt
file that is **79.7M against 65.0M**, a 23% undercount of the population the
credit is scaled on. Fixing it raises baseline EITC and moves no benchmark,
because every EITC-relevant reform is differenced against the same baseline.

## SALT Cap, three passages

The TCJA capped the State and Local Tax (SALT) deduction at $10,000. **That is no
longer current law, and since PR #161 the module says so.** `SaltCapBaseline`
carries three named cap paths, transcribed from IRC §164(b)(6)–(7) as amended by
**P.L. 119-21 sec. 70120**:

Until 2026-12-26 a score started from what 2023's itemizers paid, kept at 2023's level in the
first year scored and growing 3% a year. Nobody started to itemize under a higher cap, the AMT
was left out, and 5% was added for a response whose size no source gives. Ending the cap came
to +$740.3B that way, and the comparison with Tax Foundation read 14.2% under.

## Premium Tax Credits: repeal — CBO's own credit path, net of its own offsets (Wave 7, PR #131)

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

## TCJA Extension: History

From 2026-12-23 to 2026-12-28 the score added up what CBO, CRS and Penn Wharton had published for
each part, $3,893B for the whole law and $5,119B without the SALT cap, so its comparisons tested
nothing ([lane record](lanes/REVIEW_tcja_extension_scope.md)). Before that the module
scored the extension at $4,582B with a single factor that brought it to CBO's $4.6 trillion total,
and its parts were typed in. Against JCT's own provision rows those parts missed by 36% on average.

## Overlapping Generations Model: before December 2026

It was rebuilt in December 2026. Until then this section said that a faulty starting point
mattered for the size of the results and not for their direction. That was wrong, and
[Before December 2026](#before-december-2026) says for whom.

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

## vs. TPC, one paragraph

Until 2026-12-23 this section reported seven tables with gaps of 0.00 to 5.65
points. Six of the seven were not what they cited, so those figures are withdrawn
(`ERR-2026-012`).

## Three sentences from chapters that stayed

On surtaxes on all income:

> Until December 27, 2026 the whole of it had the weaker response of ordinary income
> ([lane record](lanes/REVIEW_congress_surtax.md)).

On the comparisons of the SALT scores:

> On the first run, before the money counted in the fiscal year it arrives in, they were 1.2%, 3.3% and
> 6.8% over. Three of the four had come out above the range written down for them then, and nothing was
> changed after it.

On the household calculation behind "Who pays" for the SALT cap:

> Until December 2026 it always started from $10,000.
