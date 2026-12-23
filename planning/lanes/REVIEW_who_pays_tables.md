# Lane `REVIEW_who_pays_tables`: make each "Who pays" table match its page's score

**Status:** built. Sections 1 to 7 were committed before any code (`b2c9946f`) and are unchanged since. The outturn is at the end.
**Opened:** 2026-12-22, on Laurence's go-ahead to fix the two errors found in the project review of the same day. The first was `REVIEW_income_class_split.md`. This is the second.
**Found by:** reading all 29 tables beside their pages. No scorecard row was read to find or design the change.
**Touches:** `fiscal_model/distribution_*.py`, a new `fiscal_model/distribution_laws.py`, `fiscal_model/microsim/engine.py`, `fiscal_model/result_views.py`, the household pilot in `fiscal_model/models/`, the "Who pays" section of the site, one classroom exercise, and their tests.

The new method was run in scratch on all 29 tables before this document was written, on commit `5c5536f4` plus uncommitted code. Every expected number in section 4 comes from that run, and the committed code has to reproduce it.

---

## 1. What is wrong

The site shows a "Who pays" table on 29 proposal pages, and the live engine builds the same table for custom proposals on Tailor.

**1.1 Two proposals share one table.** Making the $40,000 SALT cap permanent shows the table for repealing the cap: $111.1 billion, 97.8% of it to the top fifth. The mapping reads any SALT expansion as "no cap". The repeal page has a smaller version of the same problem. Its table starts from the old $10,000 cap, while its score starts from the $40,000 cap that is now law.

**1.2 Three proposals share another.** Extending the whole 2017 tax law, extending it without the SALT cap, and extending only its rate cuts all show the same shares and the same $460.0 billion. That total is a typed default. The scores for those pages in FY2026 are $398.2 billion, $557.5 billion and $265.5 billion.

**1.3 Capital gains are missing.** The three surtaxes (5 points above $1 million, 3 points above $2 million, 2 points above $400,000) are written on all taxable income or on AGI, and their scores include gains and dividends. Their tables apply the added rate to ordinary income only, and total $24.6 billion against a score of $88.2 billion for the first of them.

**1.4 Averages leave people out.** The "Average change" column divides by the returns a proposal reaches, in the methods for payroll taxes, credits and capital gains, and by all returns in the group everywhere else. So both child credit pages show the same average in every fifth ($1,300 and $1,000), and the Social Security donut page shows $103,757 for the top fifth. Published distribution tables divide by everyone in the group.

**1.5 The child credit tables use a flat amount per child.** Both credit scores start from the $1,000 credit that applied before the 2017 tax law. The household calculation always started from today's credit, so these two pages were sent to a rougher method that knows neither incomes nor phase-outs.

**1.6 Totals disagree with the score.** The table and the headline come from different calculations, and the page says "Read it for who pays, not for how much". The gap runs from nothing to more than six times (the $40,000 SALT cap).

**1.7 Counts of who pays more that count nothing.** The method for payroll taxes marks every return in an IRS income class as paying more when the class average is above the threshold. That is why four pages show 38.7% or 7.7% of the top fifth paying more, and why the 13.4% payroll rate shows 100% of returns paying more, including those with no wages. The method for the 2017 law derives its count from the dollar share and stops it at 95%. For SALT the count depends on who itemizes, and the household file has 77.7 million of its 160.6 million returns itemizing where CBO has 15.3 million for the same year.

## 2. The rules, fixed here

**2.1 Two laws, named.** A table is the tax bill under the proposal less the bill under the law its score starts from. One function names both for each proposal, and both go through the same household calculation. A proposal whose starting law is the calculator's own keeps an empty starting law, so nothing changes for it.

| Proposal | Starting law | Proposal |
|---|---|---|
| Repeal the SALT cap | the cap in law that year (P.L. 119-21 sec. 70120) | no cap |
| $40,000 SALT cap permanent | the cap in law in 2030, $10,000 | the raised cap continued, shrinking at high incomes |
| Child credit, both pages | the pre-2018 credit the score starts from | the proposal's own schedule |
| Rates-only extension | the rates and brackets CBO's February 2024 edition had returning in 2026, in 2025 dollars | today's |
| Surtaxes | the calculator's own law | the added rate on taxable income or AGI, whichever the score uses |
| Capital gains rate (Tailor) | the calculator's own law | the added rate on gains and dividends stacked above the threshold |

**2.2 The 2017 law without its SALT cap** is the published split of the full extension plus the cost of dropping the cap, shared out as the Joint Committee on Taxation shares a repeal of the cap. This replaces a second set of shares that had no source.

**2.3 The dollars are the score's.** The table's total is the score's own effect before any behavioral response, in one fiscal year. The household file or the bracket method supplies only the split. Every group is multiplied by one factor, so shares do not change. If the two totals have opposite signs, or some groups gain while others lose, nothing is scaled and the page says so.

**2.4 The year** is the first fiscal year whose effect is at least 90% of the next year's. That is FY2026 for most, FY2027 where FY2026 catches only part of a year, FY2030 for provisions that current law keeps until 2028 or 2029, and FY2035 for the payroll rate that is still phasing in at the end of the window.

**2.5 Averages** divide by every return in the group. Returns and incomes are carried from the income year (2023 for the household file, 2022 for the bracket method) to the table's year with CBO's February 2026 projections of returns and of AGI. Income cutoffs stay in the income year's dollars, and the page gives the year.

**2.6 Counts** of who pays more or less appear only where returns are counted one by one, and never for SALT.

**2.7 What the page says.** It gives the table's year, the total from the score, what the household file gives on its own, which two laws are compared, and who is assumed to bear a tax that is not paid on a return.

## 3. Choices that would change a number, and why they were not made

- **Bracket tables stay on 2022 incomes.** The published shares for the 2017 law are laid out on 2022 income tenths. Moving them to 2023 incomes takes that page's top fifth from 65.5% to 62.4% with no new information about who gains.
- **Deductions are held at 2025 law on both sides of the rates-only table.** Giving both sides the old deductions and exemptions moves the top fifth's share from 76.6% to 79.3%. The page says what is held.
- **The household file is not aged to 2026.** Its incomes are for 2023. Rule 2.3 makes that harmless for totals. It still matters for shares, and it is listed in section 7.

## 4. Expected numbers

**4.1 All 29 tables.** "Method's own" is the total before rule 2.3, blank where the method only shares out dollars. Billions; positive means people pay more.

| Page | Year | Total now | Total, $B | Method's own, $B | Top fifth, average now | Top fifth, average | Top fifth, share now | Top fifth, share |
|---|---|--:|--:|--:|--:|--:|--:|--:|
| `across-the-board-rate-cut-5pp` | FY2026 | -516.4 | **-626.4** | -516.4 | -$10,947 | **-$12,901** | 68.3% | 68.3% |
| `middle-class-rate-cut-2pp` | FY2026 | -118.0 | **-140.1** | -118.0 | -$3,389 | **-$3,910** | 92.5% | 92.5% |
| `top-rate-39-6` | FY2026 | 31.4 | **45.8** | 31.4 | $973 | **$1,381** | 100.0% | 100.0% |
| `top-rate-45` | FY2026 | 64.0 | **106.4** | 64.0 | $1,985 | **$3,209** | 100.0% | 100.0% |
| `medicare-surcharge-2pp` | FY2026 | 24.1 | **55.4** | 49.8 | $748 | **$1,670** | 100.0% | 100.0% |
| `millionaire-surtax-5pp` | FY2026 | 24.6 | **88.2** | 80.4 | $762 | **$2,660** | 100.0% | 100.0% |
| `ultra-millionaire-surtax-3pp` | FY2026 | 9.9 | **47.1** | 38.4 | $307 | **$1,420** | 100.0% | 100.0% |
| `tcja-full-extension` | FY2026 | -460.0 | **-398.2** |  | -$9,335 | **-$7,691** | 65.5% | 65.5% |
| `tcja-extension-no-salt-cap` | FY2026 | -460.0 | **-557.5** |  | -$9,335 | **-$12,377** | 65.5% | **75.3%** |
| `tcja-rates-only` | FY2026 | -460.0 | **-265.5** | -257.2 | -$9,335 | **-$6,133** | 65.5% | **76.6%** |
| `ctc-expansion-2021` | FY2026 | -85.8 | **-160.0** | -154.5 | -$1,300 | **-$1,618** | 9.1% | **33.5%** |
| `ctc-extension` | FY2026 | -54.5 | **-60.0** | -76.2 | -$1,000 | **-$896** | 22.0% | **49.5%** |
| `eitc-childless-expansion` | FY2026 | -15.4 | **-17.8** | -15.4 | $0 | $0 | 0.0% | 0.0% |
| `salt-cap-repeal` | FY2026 | -111.1 | **-49.6** | -57.3 | -$3,374 | **-$1,496** | 97.8% | **100.0%** |
| `salt-cap-40k-permanent` | FY2030 | -111.1 | **-17.2** | -55.4 | -$3,374 | **-$483** | 97.8% | **95.6%** |
| `corporate-28pct` | FY2027 | 138.5 | **120.7** |  | $3,132 | **$2,577** | 72.9% | 72.9% |
| `corporate-15pct` | FY2027 | -118.7 | **-103.5** |  | -$2,684 | **-$2,209** | 72.9% | 72.9% |
| `niit-expand` | FY2026 | 41.2 | **25.0** | 41.2 | $3,299 | **$737** | 100.0% | 100.0% |
| `ss-cap-90pct` | FY2026 | 68.3 | **80.0** | 68.3 | $5,461 | **$2,359** | 100.0% | 100.0% |
| `ss-cap-eliminate` | FY2026 | 300.2 | **320.0** | 300.2 | $24,019 | **$9,437** | 100.0% | 100.0% |
| `ss-donut-250k` | FY2027 | 257.3 | **205.0** | 257.3 | $103,757 | **$6,001** | 100.0% | 100.0% |
| `ss-payroll-rate-13-4` | FY2035 | 79.6 | **120.5** | 79.6 | $1,303 | **$1,770** | 52.8% | 52.8% |
| `cap-employer-health-exclusion` | FY2026 | 31.2 | **31.2** |  | $584 | **$556** | 60.4% | 60.4% |
| `charitable-deduction-cap` | FY2026 | 12.5 | **12.5** |  | $364 | **$346** | 93.9% | 93.9% |
| `step-up-basis-eliminate` | FY2026 | 43.6 | **43.6** |  | $1,328 | **$1,264** | 98.3% | 98.3% |
| `car-loan-interest-deduction-permanent` | FY2030 | -2.2 | **-2.3** |  | -$30 | **-$29** | 43.8% | 43.8% |
| `overtime-deduction-permanent` | FY2030 | -13.0 | **-13.3** |  | -$138 | **-$131** | 34.3% | 34.3% |
| `senior-deduction-permanent` | FY2030 | -31.6 | **-32.0** |  | -$469 | **-$438** | 47.8% | 47.8% |
| `tips-deduction-permanent` | FY2030 | -6.2 | **-6.3** |  | -$31 | **-$29** | 15.8% | 15.8% |

**4.2 Shares by fifth, lowest to highest, on the six pages where they move.** They do not move on the other 23.

| Page | Now | Expected |
|---|---|---|
| `ctc-expansion-2021` | 21.8, 21.8, 21.8, 25.5, 9.1 | 5.6, 15.1, 19.8, 25.9, 33.5 |
| `ctc-extension` | 0.7, 20.0, 26.4, 30.8, 22.0 | 0.6, 9.0, 16.6, 24.3, 49.5 |
| `tcja-rates-only` | 0.7, 3.5, 9.0, 21.3, 65.5 | 0.0, 0.8, 6.0, 16.6, 76.6 |
| `tcja-extension-no-salt-cap` | 0.7, 3.5, 9.0, 21.3, 65.5 | 0.5, 2.4, 6.4, 15.4, 75.3 |
| `salt-cap-repeal` | 0.0, 0.1, 0.3, 1.7, 97.8 | 0.0, 0.0, 0.0, 0.0, 100.0 |
| `salt-cap-40k-permanent` | 0.0, 0.1, 0.3, 1.7, 97.8 | 0.0, 0.2, 0.7, 3.4, 95.6 |

**4.3 The household pilot** under "Other scoring models" reads the same two laws. Ten-year deficit effect:

| Page | Now | Expected |
|---|--:|--:|
| `millionaire-surtax-5pp` | -294.2 | **-861.0** |
| `ultra-millionaire-surtax-3pp` | -119.5 | **-384.3** |
| `medicare-surcharge-2pp` | -273.5 | **-532.2** |
| `tcja-rates-only` | not covered | **+2,711.2** |
| `ctc-expansion-2021` | not covered | **+1,544.7** |
| `ctc-extension` | not covered | **+762.2** |

Its other five results do not change. It still declines SALT, because its file carries no itemized deductions. It still declines a capital gains rate change. It has no behavioral response, and for a gains rate the response is most of the answer.

**4.4 Counts removed.** The five payroll and investment tax pages, the two pages that extend the whole 2017 law with and without the SALT cap, and the two SALT pages stop showing "Paying more" and "Paying less".

## 5. What must not move

- Every score. `cold_holdout.py --json`, `run_loo.py --donor-matrix`, the sealed battery and every file in `site_data/presets/` stay byte-identical, apart from export dates.
- The seven published distribution tables the engine is checked against. They compare shares, the full 2017 law keeps its published split, and the others start from the calculator's own law. The scratch run gave an identical validation dashboard.
- Build's measured overlaps and its values packages. They read the older one-sided mapping, which this lane leaves alone.

## 6. What would show this lane is wrong

- A figure in 4.1 to 4.3 lands more than $0.1 billion, $1 per return or 0.1 point from its expected value.
- A table's total differs from the score's own year on any page, or its groups do not add to its total.
- Anything in section 5 moves.
- Running a proposal whose starting law is the calculator's own gives a different bill from the plain calculation of today's law.

## 7. Left alone, and why

- **Who itemizes in the household file.** 77.7 million returns itemize there, 32.0 million of them below $50,000. That lowers taxable income in the middle of the distribution and is the reason SALT counts are hidden. It needs its own lane, because fixing it moves the published-table checks.
- **The household file's incomes and rules.** It has 2023 incomes and 2025 rules. Aging it to the table's year is the other half of that lane.
- **The $40,000 SALT cap score.** The score gives $17.2 billion for FY2030 and the household file $55.4 billion. The table follows the score. Which one is closer goes to the sweep of all 61 proposals.
- **The published split for the 2017 law.** It gives the top fifth of returns 65.5%, where CBO's own table gives the top fifth of households 57.2%. Part of that is returns against households and part is how CBO's tenths were laid onto dollar classes. Also for the sweep.
- **Payroll by income class.** The method compares 2022 incomes with a 2026 wage cap. That only affects how dollars split by income class.
- **Build's overlap measurement** still reads both SALT proposals as repeal and prices surtaxes on ordinary income only. It stacks several proposals on one starting law, so it cannot take two laws each without a design of its own.
- **`policy_tags_generated.py`** was already out of date on `main` before this lane. It labels the insulin cap a spending cut, though the cap adds to the deficit. Regenerating it here would mix an unrelated change into this one.

---

## Outturn

2026-12-23, on the final code. Tables are in billions for one fiscal year, and positive means people pay more.

### 1. What was registered, and what came out

| Registered | Found |
|---|---|
| 29 tables (4.1), read from the site's own files | 28 match in every fifth: year, total, method's own total, averages and shares. One differs, explained in 2. |
| Shares move on six pages (4.2) | They move on those six as registered, and on the page in 2. |
| Six pilot figures (4.3) | All six as registered. The other pages' figures are unchanged. |
| Counts removed on nine pages (4.4) | Removed on those nine. |
| Table equals the score's own year on every page | True for all 29, in fifths, tenths and dollar classes. A site test now checks it on every build. |

### 2. The one table that differs: the 13.4% payroll rate

The bracket method takes 70% of a class's AGI as wages. The IRS class for returns with no income has negative AGI, so the registered run gave it negative wages and a payroll tax cut. The code now counts that class's wages as zero.

| | Registered | Found |
|---|--:|--:|
| Table total | 120.5 | 120.5 |
| Method's own total | 79.6 | 80.8 |
| Averages by fifth, lowest to highest | $25, $251, $472, $835, $1,770 | $72, $247, $465, $823, $1,745 |
| Shares by fifth | 0.7, 7.5, 14.1, 24.9, 52.8 | 2.2, 7.4, 13.9, 24.6, 52.0 |

No other payroll page changes, because the others start far above that class.

### 3. What did not move

- `cold_holdout.py --json`, `run_loo.py --donor-matrix`, `run_validation_dashboard.py` and `sealed_battery.py` were run on `main` and on this branch side by side. All four outputs are byte-identical, so no score, scorecard row, published distribution check or sealed reading moved.
- The export writes a new snapshot because the snapshot carries the corrections list, which gained one entry. Every other figure in it is the same as in the last one (`2026-12-22-64f8dd555431`).
- Build's overlaps and values packages are unchanged.

### 4. Changed beyond the tables

- **The pilot's reason on the $40,000 SALT page** now says that the proposal changes nothing in 2026, the one year the pilot runs. Before, it said the household file has no itemized deductions, which is true of repeal.
- **The opening line of a proposal page** quotes the table's own year, names the income group in the dollars it is measured in, and speaks of tax filers, because the table counts returns and not households.
- **The classroom exercise** on how progressive three proposals are asked students to rank them on "Average change". It now uses the change as a share of after-tax income, since an average in dollars is largest at the top for almost any tax.
- **`docs/METHODOLOGY.md`** gives the rules in section 2. The fixed 2024 income cutoffs it printed are used only by the archived Streamlit app.

### 5. For the sweep of all 61 proposals

- The two SALT questions and the published split of the 2017 law from section 7.
- Who itemizes in the household file, which is the largest known error left in these tables.
