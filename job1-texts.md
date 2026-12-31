# Job 1: the texts, records and one test for "the families of each year"

Read `common.md` first. You write text here. You change no code that computes.

## What happened

"Who pays", the totals with economic feedback, the change in work and Build's overlaps rest on a file of
American households for 2023. For a later year the calculator has to raise it to that year.

- **The old way.** Each kind of income grew by CBO's growth since CBO's own estimate of 2023. That estimate was
  not the count of the IRS. The number of families, and with it the number of children and adults, grew with
  the number of tax returns. Deductions grew with the average income.
- **The new way.** `fiscal_model/microsim/families_by_year.py` gives the file, for each year, the number of
  children, of adults under 65 and of adults of 65 and over that CBO projects, CBO's number of tax returns,
  CBO's amount of each kind of income, and CBO's shares of all income for the top 1%, 5%, 10%, 25% and 50%
  of returns. These are the incomes that the tax returns behind the scores already have
  (`fiscal_model/income_classes.py`). `fiscal_model/microsim/year_law.py` still gives the law of the year.

No score moved. Tables, totals with economic feedback and overlaps moved.

Read these before you write. They are correct and finished, so use their words and do not change them:

1. `planning/lanes/REVIEW_families_of_each_year.md`: section 1 (what was wrong), 2 (method), 7 and 8 (outcome). It
   is the only source of numbers for your texts.
2. `docs/METHODOLOGY.md`, the sections "The Incomes of a Year" and "The Families and the Law of a Year".
3. The docstrings of `families_by_year.py` and `year_law.py`.
4. `docs/STYLE_SHEET.md`.

## A. Texts that still describe the old way

1. `docs/ARCHITECTURE.md`. The API example with `revenue_feedback`, `interest_on_existing_debt`, `debt_service`,
   `dynamic_adjusted_impact`, `hours_pct`, `share_spent`, `gdp_effect` and the first year's fields: run
   `python -m pytest tests/test_architecture_doc.py -q` and set the document to what the code gives, until it passes.
   Step 4 with `households_in(year)`: `families_by_year.py` makes the families, `year_law.py` the law. The row on
   CBO's population projection: it now gives the number of children in the two child credit pages, and of
   children and adults in the household file of a later year.
2. `docs/VALIDATION.md`, the sentence that starts "For a table of a later year each kind of income is raised".
   Change nothing else in that file.
3. `docs/BASELINE_ROLLOVER.md`: `BENEFITS_PAID` is in `microsim/families_by_year.py` now. The step on CBO's
   population projection covers the number of children and of adults, for the child credits and the household
   file. Check in which test file the test for a missing year is, and name that one.
4. `CLAUDE.md`: the bullet that starts "The household tables, the change in work, the second estimate and Build's
   overlaps take the families and the law of one year from". Families come from `microsim/families_by_year.py`,
   the law from `microsim/year_law.py`, and nothing else sets either. The file has CBO's number of children, adults
   and returns and the amounts of income of the returns behind the scores. Name the plan
   `REVIEW_families_of_each_year.md` in place of `REVIEW_incomes_by_kind.md`. In the table "Where things are", row
   "Households", add `microsim/families_by_year.py`. The file may have at most 25,000 bytes and has almost that
   many now, so keep the new bullet as short as the old one.
5. `planning/ROADMAP.md`: take item 1 out, it is done. Renumber the other two. Nothing else.
6. Docstrings and comments, no code: `fiscal_model/cbo_income_detail.py` (module docstring: the household file no
   longer takes growth from it but amounts, through `families_by_year`), `salt_itemizers.py` (`growth_since_2023`
   now carries only thresholds in dollars), `income_classes.py` (the household file uses its amounts too; add
   `groups_in_the_tables` to `__all__`), `household_response.py`, `credits_current_law.py` (add
   `average_over_children` and `numbers_by_age_of_child` to `__all__`).
7. Ask's notes in `fiscal_model/assistant/knowledge/`: `jct_distributional_methodology.md` and
   `tpc_tcja_distribution.md`, where they say how the household file gets to a later year.
8. `README.md`, `fiscal_model/data_files/methods_modules.yaml`, `scripts/rehearse_new_edition.py`, and `web/`: look
   for the same.
9. Then search the whole repository for any other sentence that describes the old way. Leave out finished plans
   in `planning/lanes/`, `planning/*_RECORD.md`, older entries of `docs/CHANGELOG.md`, older entries of `errata.json`
   and `site_data/`: they are records. Correct what is no longer true. Put what you looked at and left alone in
   your report, one line each.

## B. Records

1. `fiscal_model/data_files/errata.json`: a new first entry `ERR-2026-060`, with the same fields and in the form of
   `ERR-2026-059`. `date_logged` "2027-01-01". `affected_presets`: every page id in the tables of section 8 of the plan
   whose table or total moved. `support`: the path of the plan and the quote "The highest incomes grow too little."
   The summary in four to six plain sentences: what was wrong, what is done now, and the two or three largest
   effects with their numbers before and now.
2. `docs/CHANGELOG.md`: a new entry above the newest one, `## 2027-01-01 — The families behind "Who pays" have CBO's
   people and incomes of each year`. One paragraph, then five to seven bullets that each start with a bold lead, in
   the form of the entry below it. Lines of at most 126 characters. Say what moved, what got worse (the check on
   ending the deduction for mortgage interest, and today's income tax of 2035 at 2.1% over CBO's), and how many
   ranges were missed.
3. `web/lib/changes.ts`: below the block with `YEAR_REASONS` add `FAMILIES_DAY = "2027-01-01"` and
   `FAMILIES_REASONS` with a loop of the same form, and the address of pull request 487. Five pages need a reason,
   because their total with economic feedback moves by more than 0.5%: `top-rate-45`, `millionaire-surtax-5pp`,
   `millionaires-surtax-act`, `working-americans-surtax` (people with the highest pay keep a little less of one more
   dollar than before, and they have more of all pay, so work falls a little more) and `eitc-childless-expansion`
   (among main earners with low pay, what is kept of one more dollar falls more than before). Each text is one
   or two sentences, says that the score itself did not move, and has no number.

## C. One test

In `tests/test_families_by_year.py` add a test that reads the tables of numbers in the section "The Families and the
Law of a Year" of `docs/METHODOLOGY.md` and compares each with what the code gives, rounded as printed. Look at how the
tests of the section "The Incomes of a Year" do it. If a number in the document differs from the code, do not change
the document: put it in your report.

## How to write

Plain full sentences, US spelling, no em dashes, no marketing words, nothing like "significantly" or "robust". One fact
per sentence. Documents say "the calculator", pages of the site speak as "I". Say what is so today: no "now uses", no
"previously", except in the changelog and the errata. Write "with economic feedback" and "behavioral response". Do not
type an accuracy average. Never reword a line that `errata.json` quotes from another file.

## Before you finish

```
python -m pytest tests/test_architecture_doc.py tests/test_instruction_file.py tests/test_errata.py \
  tests/test_methods_document.py tests/test_readme.py tests/test_knowledge_search.py tests/test_knowledge_figures.py \
  tests/test_families_by_year.py -q -n 2
ruff check fiscal_model tests scripts
cd web && npm test
```

Two failures are expected and not yours: a test that compares errata or the changes page with the newest export, and
figures of "Who pays" checks that `scripts/build_current_evidence.py` writes later.

Write `report-1.md` (at most 80 lines): the files you changed with one line each, the sentences you left alone, your
doubts, and the output of the tests in short.
