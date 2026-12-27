# Getting ready for CBO's next projection

Written 26 December 2026, before any code. No score may move in this lane.

## 1. Why now

CBO plans to publish its budget and economic projections for 2027 to 2037
"early in 2027" ([publication 62934](https://www.cbo.gov/publication/62934)). Its
post about release dates gives no day yet
([62922](https://www.cbo.gov/publication/62922)). Every live page names CBO's
February 2026 projection and scores fiscal 2026 to 2035. When the new edition
comes out, both have to change on every page at once.

`docs/BASELINE_ROLLOVER.md` lists the steps. Nobody had tried them, so I did.
I added a made-up edition to a scratch copy: CBO's tables with the first year
dropped, 2037 added, dollar amounts 3% higher and growing half a point faster,
and tax thresholds 1% higher. Then I changed every constant that names the
edition, scored everything again, exported the site and built it.

## 2. What the rehearsal showed

1. **The pages follow.** The export and the site build finish. The pages name
   the new edition and score fiscal 2027 to 2036. 51 of the 61 proposals move.
   The other ten carry amounts that are typed in or copied from a published
   score.
2. **17 of the 118 comparison rows move too, and none should.** A row compares
   the calculator with a published estimate, on the projection in use when that
   estimate was made. A new projection says nothing about how well the
   calculator did. The 17 rows take their edition from the same constants as the
   live pages: `corporate_28_current_law`, `corporate_15_current_law`,
   `ctc_2021_current_law`, `eitc_childless_2021_indexed`,
   `biden_estate_reform`, `repeal_individual_amt`, `repeal_corporate_amt`,
   `amt_repeal_current_law`, `extend_enhanced_ptc`,
   `employer_health_limit_median`, `salt_cap_repeal_current_law`,
   `foreign_profits_full_rate`, `export_deduction_repeal`,
   `keep_tips_deduction`, `keep_overtime_deduction`, `pl119_21_salt_cap_40k`
   and `illustrative_1pp_all`. My first run found only 13. The script that made
   the edition had skipped every table row with "corporate" in its name, because
   the word contains "rate". I found that when two rows on foreign income stood
   still. Moving the ten years alone, on the same edition, moves no row.
3. **13 files name the edition.** Miss one of them, and a page
   mixes two projections without an error. That has happened before: until
   23 December the corporate pages named February 2026 over receipts from
   February 2024 (`ERR-2026-015`).
4. **Some sentences would still name the old edition or the old ten years**: the
   notes on corporate taxes, IRS money and the 2017 tax law, the two notes that
   count how many of "fiscal 2026 to 2035" a proposal covers, the "Today's law"
   panel, the Methods page and three classroom exercises.
5. **174 tests fail.** Most of them hold a method to the figure it was
   registered at. That figure is right for February 2026 for good. They would
   hide the few dozen that say a page is out of date.

## 3. The design

**One switch.** A new module, `fiscal_model/edition.py`, holds what is known
about each edition (its name, publication date, document and first projected
year) and two constants:

- `LIVE_EDITION`, the edition the site, the API, Ask and the older app run on;
- `COMPARISON_EDITION`, the edition a comparison row runs on unless it names another.

Every module asks `current_edition()` when it runs, in place of its own
constant. The first year of the app's window comes from the live edition too.
On the day, new data plus one changed line moves every page.

**Rows stay where they are.** The functions that score comparison rows run
inside `on_edition(COMPARISON_EDITION)`. A row that names its own edition keeps
doing so. The value is held for one call at a time, so a page scored at the same
moment is not affected. Two cached functions depend on the edition without
saying so (the family-by-family credits and the cost of the state and local tax
deduction). Their caches get the edition as part of the key.

**A comparison says which projection it ran on.** After the switch, a page and
the row beside it can cover the same ten years and give different totals. The
export gets one new field, and the page adds the row's projection to the
sentence about the check when it is not the page's own.

**Sentences read the edition** where they are true for any edition. Sentences
that state a fact about one edition (what CBO assumed about tariffs, how many
people it expects to have subsidized coverage) stay typed, and a test lists them
for the day.

**Tests that hold a method to a registered figure name the edition** the figure
was registered on, so they keep passing. What still fails after the switch is
then the list of texts to update.

**Two new guards:**

- a test that switches the live edition to January 2025, which CBO's tables here
  already hold, scores all 118 rows, the option checks, the blind tests and the
  leave-one-out runs, and expects every one to stay put;
- a test that no module outside `edition.py` names the live edition in code,
  with a short list of exceptions and the reason for each.

**The rehearsal becomes a script**, `scripts/rehearse_new_edition.py`. It
repeats section 1 in a temporary copy and prints which proposals move, whether
any row moves, and which texts still name the old edition. The same comparison
is useful on the day itself.

**The Changes page** gets one reason for the day: the move to the new
projection. Its sentence says "Every score is now on the new baseline", which
would be wrong for the ten proposals with typed-in amounts, so it changes.

## 4. What does not follow the switch, on purpose

- `ptc.py` starts from CBO and JCT's own table of health insurance subsidies,
  which has its own release. It keeps its own name for that edition.
- The corporate credit factor was set on the February 2024 receipts and stays on
  them (`CALIBRATION_RECEIPTS_VINTAGE`).
- `tax_expenditure_distributions.CAP_INDEXATION_VINTAGE` is February 2024
  because the option it is compared with was priced then.
- The budget page's file has its own script (`scripts/build_budget_anatomy.py`).

## 5. Checks before this merges

- Every number in `site_data` is the same as on `main`. The one new field is the
  only difference in the comparison rows.
- `cold_holdout.py --json`, `run_validation_dashboard.py` and
  `run_loo.py --donor-matrix` print what they print on `main`.
- The rehearsal, run again on the finished code: no row moves.
- The whole test suite, the type check, the site's tests, and the site built
  both on today's export and on the rehearsal's.

## 6. On the day

A separate pull request with its own plan, written before the new scores are
looked at: CBO's new tables, the changed line, the new export, the sentences the
tests name, and what changed for each proposal and why. The rollover document
will be rewritten around the switch.

## 7. Outturn

*Written 2026-12-27, in this lane's last commit.*

### 7.1 The checks of section 5

| Check | Result |
|---|---|
| Every number in `site_data` | The same for the 61 proposals, in both views, and for the 118 comparisons. The only new content is the projection each comparison ran on |
| The three accuracy reports | The same as on `main`, byte for byte |
| The rehearsal on the finished code | 51 of 61 proposals move, and none of the 118 comparisons does. In the first trial (section 2) 17 did |
| The test suite, the type check, the site's tests | 7,179 and 600 tests pass, 6 are skipped, and the type check is clean |
| The site built on both exports | Both build. 82 page views of today's site, phone width included, have no layout fault. The pages of the other one were read against it (7.3) |

### 7.2 What was built

The design is the one in section 3. `fiscal_model/edition.py` holds the editions, the
live one and the one comparisons run on. Each comparison records its projection
(`scored_baseline`), and a page names it when it is not the page's own. Four live pages do
so today: the 39.6% top rate, the two Social Security caps that stop short of ending it,
and the $3.5 million estate exemption. The steps for the day are rewritten in
[`BASELINE_ROLLOVER.md`](../../docs/BASELINE_ROLLOVER.md), and the rehearsal in them was run
as written.

One promise is met in another way. Section 3 said that a test would list the sentences
that state a fact about one projection. The test
`test_no_page_names_a_projection_the_site_has_left` only fails when there are any. The
rehearsal, and the comparison of two exports on the day, print the list.

### 7.3 What the plan did not foresee

- **Two more remembered answers.** The plan named two functions whose stored answers did
  not say which projection they belong to. There were four. The other two are the premium
  figures behind the employer health limit, and the scorers that Compare and Build keep,
  which were filed by first year alone. A test now looks for any other.
- **Typed years.** Reading the site built on the made-up projection turned up twelve
  sentences, on eleven proposals' pages, that would have been wrong on the day: "This page
  starts the tax in 2026", "one year later than this page", "For 2035, the year after their
  figures end". The rehearsal had not named them, because it looked for the projection's
  name and for the whole ten years. They now read the year from the edition in use, and the
  rehearsal lists every sentence on a proposal's page that gives only the first or the last
  of the old ten years. 25 such sentences are left, about laws and published figures.
- **Which tests still fail.** 174 did in the first trial (section 2). Those that hold a
  method to a figure worked out on the February 2026 projection now name it, and 45 are left.
  Two of those compare the made-up tables with CBO's files, and the other 43 are the list of
  texts and figures to bring up to date. 33 of the website's 600 tests fail on that copy too:
  32 for the same reason, and one because the budget page's own file still has the old years.
- **A line that CBO renames.** CBO's tables lost ten lines between January 2025 and February
  2026, and none of them is read by a score on the newer edition. The script that copies the
  budget table only prints a note about a line it can't find, and `CBOBaseline` counts an
  absent line as zero. With the Medicaid line renamed, the baseline had no Medicaid, "other
  mandatory" was $8.1 trillion larger, and the total still matched CBO's. A test now
  compares each table with the edition before, line by line.

### 7.4 Found and left as it is

- A payroll tax change typed into Ask runs on the wages CBO projected in February 2024.
  Its February 2026 path is 0.4% higher over 2026–2034. No proposal's page uses it. It is
  in the list of inputs with a schedule of their own.
- If the budget page's own file is updated later than the switch, its first year comes
  before every proposal's. The page then says which years a proposal's score covers, so
  nothing on it is wrong, but it shows no effect for that year.
- The rehearsal can't show a change in the layout of CBO's own files, because it makes its
  tables from the ones on file.
