# Lane `REVIEW_distribution_sources`: give every "Who pays" split a source, and test my own against real tables

**Status:** done. Sections 1 to 7 were committed before any code. The results are in section 8.
**Opened:** 2026-12-23, as part of working through the project review of 2026-12-22.
**Found by:** opening the documents cited for the seven "published" distribution tables, after `REVIEW_tcja_extension_scope.md` moved the 2017-law pages and their split could not be traced.
**Touches:** `fiscal_model/distribution_*.py`, a new `fiscal_model/published_distributions.py` with its data files, `fiscal_model/result_views.py`, `fiscal_model/validation/cbo_distributions.py`, `benchmark_runners.py` and `distributional_validation.py`, the "Who pays" section and the Methods page of the site, the API and Streamlit text about these checks, and their tests.

No code for the new tables or tests existed when this was committed. The shares in section 4.1 and 4.2 are arithmetic on the printed tables. The four household-file tests in section 4.3 had not been run.

---

## 1. What is wrong

**1.1 Six of the seven "published" tables are not what they say they are.** The site, the README and the API say the "Who pays" method is checked against seven published CBO and JCT tables. I opened each document they cite.

| Table in the repository | Cites | What that document is |
|---|---|---|
| `cbo_tcja_2018` | CBO 54796 | a 2018 budget option about taxing veterans' disability payments |
| `cbo_tcja_extension_2026` | CBO 60007 | a cost estimate for S. 3045, a land exchange |
| `cbo_arp_2021` | CBO 56952 | no such page |
| `jct_salt_repeal_2024` | JCX-4-24 | an amendment to H.R. 7024 |
| `jct_corporate_28_2022` | JCX-32-21 | a description of retirement-plan provisions |
| `jct_tcja_2019` | JCX-68-17 | the right document, but its shares are not the ones carried here |
| `cbo_pl119_21_2026` | CBO 61367 | the right document and the right figures |

The real 2017 figures are nothing like the ones carried. The older check in `distributional_validation.py` has the same problem. It says it holds the Tax Policy Center's 2018 table and gives the lowest fifth 1% and the top fifth 68% of the tax cut; the center's own table has 1.0, 5.2, 11.2, 18.4 and 65.3 percent and different averages.

**1.2 Five of the seven checks tested a typed split.** The 2017-law and corporate tables come from shares typed into `distribution_effects.py`, not from the household file. Two of the five read back the shares they were compared with.

**1.3 Seven proposal pages show a split nobody can trace.** They are the 2017-law extension with and without the SALT cap, the corporate rate at 28% and at 15%, the $50,000 cap on the health insurance exclusion, the 28% limit on charitable deductions, and taxing gains at death. Tailor shows the corporate one too.

## 2. The rules, fixed here

**2.1 A split is published, computed, or absent.** Every "Who pays" table must be one of three things: a published table shown in its own income groups with a link; a split computed from a named data file, with the method stated; or missing, with the reason. Shares with no source are deleted, not kept as a fallback.

**2.2 A published table keeps its own groups and units.** If the source ranks families by income adjusted for family size, the page says families and says how they are ranked. A grouping the source does not print is not offered. The dollars still go on the score's own year with one factor, as in `REVIEW_who_pays_tables.md` section 2.3, counting from the table's own year.

**2.3 Which source for which page.**

| Page | Split |
|---|---|
| 2017-law extension | Treasury, *The Cost and Distribution of Extending Expiring Provisions of the Tax Cuts and Jobs Act of 2017*, January 10, 2025, Table 2 (Scenario A), 2025. Tenths as printed; fifths are sums of two tenths. |
| The same without the SALT cap | The Treasury table for the extension, plus JCT's table for ending the $10,000 cap (JCX-35-19 Table 4, 2019) for the cost of dropping the cap. The two are joined by counting down from the highest income, with JCT's counts of all returns by class from JCX-10-19 Table 3. Inside a JCT class the cut is spread evenly over its returns. |
| Corporate rate, 28% and 15%, and any corporate rate on Tailor | JCT memorandum of August 3, 2021, Table 4, the effect of a 28% rate in 2031, the year that shows JCT's long-run view of who bears the tax. The same shares are used for a cut, and the page says so. |
| 28% limit on charitable deductions | Computed: what each IRS income class gave in 2023, times how far its tax rate is above 28%. It is the calculation the score itself uses. |
| $50,000 cap on the health insurance exclusion | No table. No one has published a split for a cap at a dollar amount. |
| Gains at death with a $1 million exemption | No table. No one has published a split for this exemption. |

The two pages with no table quote CBO's split of the whole tax break (CBO 57413, Table 2, 2019), and say that the proposal reaches only part of it.

**2.4 My own household calculation is tested against four tables it has never seen.** Each compares the split of one tax change between two laws the calculator can run.

| Test | Published table | Laws compared |
|---|---|---|
| End the $10,000 SALT cap | JCT, JCX-35-19 Table 4, calendar 2019 | the $10,000 cap, and no cap |
| 2017 tax rates | JCT, JCX-10-19 Table 4, "Rates", calendar 2019 | today's rates and brackets, and the pre-2018 ones |
| 2017 child credit | JCT, JCX-10-19 Table 4, "Child Tax Credit", calendar 2019 | the $1,000 credit and the 2017 law's credit |
| American Rescue Plan | Tax Policy Center, T21-0039, 2021 | the three provisions the calculator has: $1,400 payments, child credit, childless EITC |

The laws are the ones the site's own tables use for `salt-cap-repeal` (with its older starting law), `tcja-rates-only` and `ctc-extension`. No parameter is set for the tests.

**2.5 Groups are matched by counting down from the top.** The published tables are for 2019 and 2021 and the file is for 2023, so a dollar cutoff means different people in each. JCT's 2019 table has 572,000 returns above $1 million, so the test takes the 572,000 returns with the highest AGI in the file, then the next 1,147,000, and so on, using the counts as printed. A record that straddles a boundary is split between the two groups. The published tables include people who do not file, who are nearly all at the bottom, and the file has only filers. Counting from the top keeps every other group intact and leaves the bottom group short, which is where the missing people belong. JCX-35-19 does not print counts of all returns, so its test uses the counts in JCX-10-19.

**2.6 What is reported.** For each test: the average gap in share points, the largest gap and its group, and the share of the whole change that would have to move to another group for the two to match (half the sum of the gaps). The average gap falls as a table is cut into more groups, and the last figure does not. The rating bands and the release gate stay as they are: an average gap of 10 points or more fails.

**2.7 The seven old tables are withdrawn.** Their names, what each cited and what that document is stay on the record in `cbo_distributions.py`, and the dashboard prints that they were withdrawn. Their accuracy figures (0.00, 2.10, 3.72, 5.65, 2.51, 0.74 and 3.96 points) are withdrawn with them and are not compared with the new ones, because they measured nothing real. CBO 61367 is real, but the split it was compared with is now Treasury's, so there is nothing of mine left in it to test.

## 3. Choices that would change a number, and why they were not made

- **CBO 61367 instead of Treasury for the 2017 law.** CBO's table is for the whole 2025 act, including provisions the page does not extend. It gives the highest-income tenth of households 57% of the tax changes, against Treasury's 59.5%.
- **The Tax Policy Center's or JCT's 2017 tables for the extension.** Both include the corporate tax cut, which is permanent and not part of an extension.
- **JCT's 2022 column for the corporate tax.** It puts the whole tax on owners, because workers' pay has not had time to respond, and gives returns above $1 million 31.6% where the 2031 column gives 23.1%. Published distribution tables normally show the long-run view. The page gives both figures.
- **Matching groups by share of units instead of by count.** JCT's table has 177 million units, the file 160.6 million. Matching shares would shrink every upper group by 9%. The lane reports this reading beside the main one.
- **JCX-10-19's income classes are at 2017 levels and JCX-35-19's at 2019 levels.** Prices rose about 4% between them, so the counts I take for the SALT test's top classes are a few percent too small. That lowers the file's share at the top slightly. The lane reports the reading with 10% more returns in each class above $200,000.
- **The Tax Policy Center and Bipartisan Policy Center table for capping the health insurance exclusion (July 2015).** It is measured against a law that still had the tax on high-cost plans, and also repeals that tax.
- **CBO's split of a whole tax break as the split of a cap on it.** A cap reaches only the costliest plans or the largest estates.

## 4. Expected numbers

**4.1 Pages with a published table.** Percent of the whole change.

| Page | Today | New |
|---|---|---|
| 2017-law extension, lowest to highest fifth | 0.7, 3.5, 9.0, 21.3, 65.5 | 1.2, 4.2, 6.5, 15.5, 72.5 |
| the same, highest tenth | 46.2 | 59.5 |
| Without the SALT cap, highest fifth | 73.0 | 78 (within 1 point) |
| the same, highest tenth | 57.4 | 67 (within 1 point) |
| Corporate rate, $1 million and over | 34.2 | 23.1 |
| Corporate rate, $100,000 and over | not recorded | 83.9 |

**4.2 The charitable limit.** About 91% from returns of $1 million or more and 9% from $500,000 to $1 million, against 49% at $1 million and over today. Nothing below $500,000. That last part is a known fault of the rule: it reads each class's tax rate at the bottom of the class, on the married schedule, and some people between $200,000 and $500,000 do face rates above 28%.

**4.3 The four tests.** Written before the first run.

| Test | Average gap I expect | Why |
|---|---|---|
| End the SALT cap | 4 to 8 points, short at the top | the file gives returns above $500,000 about 54% where JCT gives them 71% |
| 2017 tax rates | 1 to 4 points | brackets and incomes are what the file does best |
| 2017 child credit | 1 to 4 points | the file has children by age and the credit's real phase-outs |
| American Rescue Plan | 2 to 6 points, short in the lowest fifth | the file has no non-filers |

A result outside its band is reported as it is. Nothing is adjusted to bring it back.

## 5. What must not move

- Every score, every scorecard row, the option checks and leave-one-out. `cold_holdout.py --json` and `run_loo.py --donor-matrix` must be byte-identical.
- The 13 tables the household file makes, and the tables for payroll taxes, the investment tax on business income and the four temporary deductions.
- Build's list prices, totals, overlaps and starting packages.

## 6. What would show this lane is wrong

- A published table whose groups, plus any part the source leaves out of its groups, do not add up to the page's total.
- A figure in a data file that does not match its document on a second reading.
- A page that names a source for a split the source does not print.
- A test whose two laws are not the ones the published table compares.

## 7. Left alone, and why

- **The household file.** Its itemizer count (77.7 million against CBO's 15.3 million) is the likely cause of the SALT gap. Fixing it moves many pages and is its own lane.
- **Tables for payroll taxes and the investment tax.** They are computed from IRS income classes, their method and its faults are stated on the page, and no published table was found for these designs in this search.
- **Pricing the 2017 law's provisions from returns.** Until that is done the full extension's split is Treasury's and not mine.

## 8. Outturn (2026-12-23)

**8.1 The seven pages landed where section 4 said.** Percent of the whole change.

| Page | Expected | Result |
|---|---|---|
| 2017-law extension, lowest to highest fifth | 1.2, 4.2, 6.5, 15.5, 72.5 | 1.2, 4.2, 6.5, 15.5, 72.5 |
| the same, highest tenth | 59.5 | 59.5 |
| Without the SALT cap, highest fifth | 78 (within 1 point) | 78.0 |
| the same, highest tenth | 67 (within 1 point) | 67.2 |
| Corporate rate, $1 million and over | 23.1 | 23.1 |
| Corporate rate, $100,000 and over | 83.9 | 83.9 |
| Charitable limit, $1 million and over | about 91 | 91.2 |
| Charitable limit, $500,000 to $1 million | about 9 | 8.8 |

**8.2 The four tests, run once, at commit `f2ee5926`.** `python scripts/distribution_tests.py` prints every group.

| Test | Expected average gap | Result | Largest gap | Share of the change in a different group |
|---|---|---|---|---|
| End the SALT cap | 4 to 8, short at the top | **6.89** | −23.4 at $1 million and over (52.2 published, 28.8 calculated) | 24.1% |
| 2017 tax rates | 1 to 4 | **0.90** | −4.6 at $1 million and over (14.9, 10.3) | 5.0% |
| 2017 child credit | 1 to 4 | **1.67** | +7.8 at $100,000 to $200,000 (36.1, 43.9) | 9.2% |
| American Rescue Plan | 2 to 6, short in the lowest fifth | **3.30** | −4.8 in the highest fifth (8.9, 4.1) | 8.2% |

Three are inside their bands. The rates test is just below its band, so the file did better there than I expected, and I changed nothing after seeing it. The Rescue Plan is short in the lowest fifth as expected (23.6 published, 20.2 calculated), but its largest gap is at the other end.

The two other readings from section 3 do not change the picture. Matching groups by share of units gives 7.39, 1.02, 1.91 and 2.57. Ten percent more returns in each SALT class above $200,000 gives 6.44.

**8.3 What the SALT gap says.** Below $500,000 the calculation puts 53% of the tax cut where the Joint Committee puts 29%. The likely cause is the household file's 77.7 million itemizers against CBO's 15.3 million, and I have not tested that. It is for the household-file lane, which has to run these four tests again and report them whichever way they move. Until then both SALT pages say how the calculation compares with the published table.

**8.4 Nothing on the list in section 5 moved.** `cold_holdout.py --json` and `run_loo.py --donor-matrix` are byte-identical to the parent branch at `3f640ea6`. The export changed the seven pages above and nothing else in any table. The two SALT pages gained one note each, and their tables did not change. No score, list price, total, overlap or starting package changed.

**8.5 Things that differ from the plan, or that it did not foresee.**

- Rule 2.1 reached two more places. `calculate_credit_effect`, another set of typed shares, had no caller and is deleted. The starting packages rank proposals by the highest fifth's share, and the corporate one was typed at 66%. It now comes from the Joint Committee's table (71%), and the two tax breaks with no table use CBO's split of the whole break (44% and 56%). No package changed.
- The laws each test runs use the calculator's default tax year: 2026 for the SALT cap, the rates and the child credit, and 2025 or 2021 for the three parts of the Rescue Plan. The groups are still sized by the published counts.
- The copy of the Tax Policy Center's table that I first read is on a news site. The center's own page for T21-0039 has the same number and title, and its post of March 8, 2021 gives the same averages ($3,000 overall, $2,800 for the lowest fifth, $3,350 for the middle one). The site links to the center.
- `distributional_validation.py` compared the calculator with a "Tax Policy Center 2018 table" that is not the center's. It and its tests are deleted. `distribution_households.py` was used only by the withdrawn checks and is left alone.
- `GET /benchmarks` and `GET /summary` return new fields and drop four that no longer mean anything. The changelog lists them.

**8.6 Found on the way, for later lanes.**

- On the pages that use IRS income classes, a group whose total income is negative shows a tax rate of 0.0% after the change and about −0.2% before it, though its tax does not change. The honest value is a blank.
- The same pages count returns from the 2022 IRS table, while the charitable split uses 2023 claims. The 2023 table is already in the repository.
