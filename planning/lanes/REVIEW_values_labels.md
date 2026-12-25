# Lane REVIEW-values-labels: "who pays" labels with a source, kept current

*Pre-registered 2026-12-25 against `claude/older-figures` @ `668ab22a` (PR #413), in this
lane's first commit, before any module, label, test or page was edited. The outturn is
appended at the end, in the last commit.*

## 1. What is wrong today

A fixed rule picks Build's five starting packages from labels on each proposal. One label
says who bears the proposal's cost or gets its benefit: strongly progressive, progressive,
neutral, regressive, or "not modeled". `scripts/derive_policy_tags.py` writes the labels
into `fiscal_model/policy_tags_generated.py`.

* **The labels are old.** They were last written on December 21. Ten merges since then
  changed what proposals score or whose "Who pays" table they show (#397, #399, #401 to #407
  and #412). Nothing checks the labels, so nobody was told.
* **The script refuses to run.** It stops when a proposal that was once measured on the
  household file is measured some other way, because that used to mean the computer had run
  out of memory. Two proposals now have a better table by design, so it always stops.
* **Its `--report` option also writes the file**, although it is described as printing.
* **The dividing line has no source.** A proposal is progressive when the highest-income
  fifth bears a larger share of it than a proportional tax would put on them. The code puts
  that share at 45% and describes it as "roughly the top quintile's share of the national
  tax base".
* **Four of the shares have no source either.** Where the calculator has no table of its
  own, it uses a typed share for the kind of tax: tariffs and carbon taxes 40%, energy
  credits 60%, IRS enforcement 85%, premium credits 5%. The share for the estate tax, 100%,
  has a note saying that the whole tax falls on the top 1%, which is wrong by income.

**Disclosure.** I ran the script on the old line before I looked for the line's source, and
I saw what it gives. Five corporate and foreign-income proposals become "strongly
progressive" by one hundredth: 0.71 less 0.45 is 0.26, and the band starts at 0.25. Two
starting packages change with them. Deficit hawk swaps `top-rate-39-6` for `fdii-repeal`,
and Generational steward swaps `ss-cover-state-local` for `fdii-repeal`. I then asked where
0.45 came from. I have seen the labels that the lines in §2.1 give, and I chose the lines
before computing any package on them.

## 2. The changes, fixed here

### 2.1 The dividing line

A tax change is proportional when it takes the same percentage of everyone's income after
taxes. Each group then bears its own share of that income. The Tax Policy Center's
[briefing book](https://taxpolicycenter.org/briefing-book/how-should-changes-tax-progressivity-be-measured)
calls the percentage change in after-tax income the most reliable measure of whether a tax
change is progressive.

The shares come from several sources, and each ranks its own population. So each share is
compared with the top group's share of after-tax income in a population ranked the same way:

| the share is measured on | line | where the line comes from |
|---|--:|---|
| households, by CBO | 48% | CBO, [*The Distribution of Household Income, 2019*](https://www.cbo.gov/system/files/2022-11/58353-HouseholdIncome.pdf), Exhibit 21, report p. 29. Before transfers and taxes the share is 55%. The Bureau of Labor Statistics' spending survey gives 47% for 2022 |
| the calculator's own tables, whose top group is returns of $170,000 or more | 48% | the same figure. In the tables themselves that group holds 46% of after-tax income (the household file) or 49% (the bracket tables), and a test checks that every proposal keeps its label with its own table's share |
| families or tax returns, by Treasury, the Joint Committee, and Borenstein and Davis | 56% | Treasury's January 2025 table, which is in the repository: the highest-income fifth of families, after federal taxes. The other two print no income shares, so I use Treasury's |

**The bands stay**: 25 points above the line is strongly progressive, 5 points above it is
progressive, 5 points below it is regressive. They are my choice and have no source.

### 2.2 The shares for proposals with no table

| kind of tax | today | new | source |
|---|--:|--:|---|
| premium credits | 5% | 5.6% | [CBO](https://www.cbo.gov/system/files/2021-10/57413-TaxExpenditures.pdf), Table 2, p. 14: the highest fifth's share of the premium tax credit in 2019, before the 2021 increase |
| energy credits | 60% | 60% | [Borenstein and Davis](https://nber.org/system/files/working_papers/w32688/w32688.pdf), July 2024, abstract: about 60% of household clean-energy credits, 2006 to 2021 |
| estate tax | 100% | 90% | [Tax Policy Center](https://taxpolicycenter.org/briefing-book/who-pays-estate-tax): the top tenth of earners pays 90% in 2023, so the top fifth pays at least that |
| tariffs and carbon taxes | 40% | 38.6% | Bureau of Labor Statistics, Consumer Expenditure Surveys, [2022, Table 1101](https://www.bls.gov/cex/tables/calendar-year/aggregate-group-share/cu-income-quintiles-before-taxes-2022.pdf): the highest-income fifth's share of all household spending. In the same table it has 47.3% of after-tax income. Published studies agree that the cost weighs more at the bottom: 2.2% of after-tax income in the lowest fifth and 1.4% in the highest for a [$50 carbon tax](https://www.energypolicy.columbia.edu/sites/default/files/pictures/CGEP_Distributional_Implications_CarbonTax.pdf), and 1.1% in the lowest tenth and 0.4% in the highest for [tariffs](https://budgetlab.yale.edu/sites/default/files/page_to_pdf/1425/publication_1425.pdf) |
| IRS enforcement | 85% | 85% | my figure, between the 71% of a corporate tax and nearly all of a tax on high incomes, because CBO's method assumes that the IRS looks mainly at those two. The IRS puts 57% of all underreported tax with returns above $100,000 ([2014-15](https://irs.gov/pub/irs-soi/24rpdistributionofindividualunderreporting.pdf), Table 2.4) |

The shares for the corporate tax, the employer health limit and gains at death got their
sources in PR #403. The two for wages above the Social Security cap and for the investment
tax follow from who owes those taxes.

### 2.3 The script

* It stops only when the calculator's own household table could not be computed and a
  stand-in took its place. A move to a published table, or to the families behind the
  proposal's own score, is allowed.
* `--report` prints and writes nothing.
* A test derives every label and compares it with the committed file, so a change that
  moves a label fails until the labels are written again.

### 2.4 On the page

The note above Build's five positions says that each policy carries a tag for who pays. It
gets a sentence saying how that is judged, with a link to CBO's report.

## 3. What I expect

* **No calculator score moves**, and no validation row, gate, tier, list price or error
  band.
* **Five proposals change labels.**
  * Taxing gains at death goes from strongly progressive to progressive, because CBO gives
    the highest fifth 56% of that tax break.
  * The cap on insulin costs goes from "cuts spending" and "shrinks government" to "adds
    spending" and "grows government", because it now costs $7.0B.
  * Three archived proposals on clean-energy credits become neutral, because 60% of those
    credits is close to 56% of income. They cannot enter a starting package.
* **About a dozen others change only where the label comes from**, as recorded in
  `TAG_SOURCES`.
* **No starting package gains or loses a policy.** Taxing gains at death moves down the
  list in the three that hold it. I infer this from the run in §1. There it lost the same
  label, the five corporate proposals gained one on top, and it stayed in all three.
* The sentence "most of its cost falls on higher-income households" becomes true by
  construction, because "progressive" now means that they bear at least 53% of it.

**I stop and write down why if** a package gains or loses a policy, if any other label
changes, if a proposal's label differs with its own table's share in place of 48%, or if a
score moves.

## 4. What this leaves out

* The weights that turn labels into a ranking, and the growth and generation labels. They
  are my ratings, and the site words them that way ("I rate").
* A who-pays label for the individual AMT, which stays "not modeled".
* The labels on CBO's spending options, set in `REVIEW_starting_packages.md` §2.2.

## 5. A change to §2.1, written on December 25 before its code

Writing the sentence for the page showed a fault in the second row of §2.1's table. The page
is to say "the highest-income fifth", and in the calculator's own tables the labels used
something else: returns of $170,000 or more. That is 11% of returns in the household file and
13% in the bracket tables. The "Who pays" tables on the site have cut equal fifths since
December 6. So, for the calculator's own tables:

* The label reads the same equal fifths as the proposal's page. The top one starts at about
  $120,000.
* The line is that fifth's share of after-tax income in the same table, which is 59% to 61%.
  The label then agrees with the column on the page that gives each group's change as a share
  of its income.
* A table that carries no taxes takes the families' 56%. Those are the Treasury's table and
  the two tables of families behind the 2021 child credit and the credit for workers without
  children.

The typed shares for wages above the Social Security cap, the investment tax and IRS
enforcement describe tax returns too, so they move to the 56% line. No label changes with
them.

**Disclosure.** I computed every label both ways before writing this. One more label changes.
Making the car-loan interest deduction permanent goes from strongly progressive to
progressive, because the top fifth gets 44% of it, where the narrower group gets 20%. No
starting package holds it. This meets the stop condition on "any other label" in §3, and this
section is the reason. The other stop conditions stand. With 56% as the line for every table
of tax returns, a higher payroll tax rate would have become neutral and the overtime
deduction progressive. I chose each table's own share because both shares then count the same
people.

## 6. Outturn

*Written 2026-12-25, in this lane's last commit.*

### 6.1 What changed

**No score moved**, and no comparison, accuracy figure, limit, list price or error band. The
export changes two files. `build-catalog.json` has the labels, and `values.json` the order and
the reasons in the starting packages. The other files of `site_data` are the ones PR #413 left.

**Six labels change**, the five of §3 and the one of §5:

| proposal | was | is | why |
|---|---|---|---|
| Tax gains at death | strongly progressive | progressive | the top fifth bears 56%, against a line of 48% |
| Extend the car-loan interest deduction | strongly progressive | progressive | it gets 44%, against 61% |
| Cap insulin costs | cuts spending, shrinks government | adds spending, grows government | it now costs $7.0B |
| Repeal clean-energy credits (archived) | progressive | neutral | it bears 60%, against 56% |
| Repeal electric-vehicle credits (archived) | progressive | neutral | the same |
| Extend clean-energy credits (archived) | regressive | neutral | it gets 60%, against 56% |

**Twelve others change only where the label comes from.** The three pages on the 2017 law, the
2021 child credit and the credit for workers without children have better tables than they had on
December 21. The two corporate pages take the Joint Committee's share. The three Social Security
designs above the cap and the investment tax are now read from the calculator's own tables, and
the employer health limit takes CBO's share.

**The five starting packages hold the same policies and close the same share of the gap.** Taxing
gains at death moves from 3rd to 9th in Deficit hawk, from 4th to 9th in Egalitarian and from 4th
to 6th in Generational steward. In the first two the reason beside it changes with that. It now
says what the proposal does to the deficit or to revenue, where it had said that most of the cost
falls on higher-income households.

### 6.2 Against the plan

* Each expectation in §3 held, with the sixth label that §5 had announced.
* "Progressive" now means that the top fifth bears at least 53% of a cost measured on households,
  61% of one measured on families and about 65% in the calculator's own tables. So the reason "most
  of its cost falls on higher-income households" is true wherever a measured label gives it.

### 6.3 Where the work differs from it

* **The sentence for the page** is under "Why these choices?" and not in the note above the five
  positions (§2.4), because the reasons that it explains are there. It gives all three figures. It
  also says that the five points are my choice.
* **Four Social Security options had the wrong typed share.** The chained price index, coverage of
  state and local workers, the higher tax rate and the later retirement age do not fall on wages
  above the cap, but the code gave them that share, 98%. They now count as proportional when no
  table is at hand. Each has its label from a table or by hand, so none changed.
* **The older package builder,** which no page uses, now compares each proposal with its own line
  too.

### 6.4 No erratum

No page prints a label or one of these shares. The two reasons that changed had been true: CBO
gives the highest-income fifth 56% of the benefit of leaving gains at death untaxed.

### 6.5 Checks

The full test suite, the type check, the linter, the website's 552 tests and its layout check pass.
The new test file derives all 61 proposals' labels and takes about ten seconds.

### 6.6 For later

* A label for the individual AMT, once I find a published table of who pays it.
* The share for the premium credits is from 2019. Congress had not yet raised the credits, and
  people with higher incomes gained from that. The label is safe as long as the top fifth's
  share is under 23%.
