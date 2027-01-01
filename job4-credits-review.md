# Job 4: find errors in "the credits' scores on the families of each year"

Read `common.md` first (this job starts from the branch `claude/credits-on-families-of-each-year` instead). You
change nothing. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code.**

1. Read `planning/lanes/REVIEW_families_in_credit_scores.md` for what the change is meant to do and what came out.
2. Read the change:
   `git diff origin/claude/household-incomes-of-each-year...origin/claude/credits-on-families-of-each-year -- '*.py'`,
   above all `fiscal_model/credits_current_law.py`, `fiscal_model/microsim/families_by_year.py`
   (`without_deductions_in`, `raised_to`), `fiscal_model/monthly_child_credit.py`, `fiscal_model/keep_your_pay.py`.
3. Look for real errors: families or incomes counted twice or lost, a weight mixed up with a count, a year or an
   edition mixed up (the comparisons run on other years than the pages), an answer kept under a key that is too
   coarse, a column of the file that a credit reads and that is no longer raised to the year (wages of both spouses,
   self-employment, unearned income, Social Security, the count of children by age), a rule on students, dependents
   or Social Security numbers that the new path skips, a docstring that says what the code does not do.
4. Prove each one with a short script outside the repository and its output. Without a number it goes under "Not
   shown".

**Part B, the texts.**

5. Read the same diff for `docs/METHODOLOGY.md`, `docs/CHANGELOG.md`, `planning/`, `README.md`, `web/lib/changes.ts`,
   `fiscal_model/validation/public_limitations.py`, `fiscal_model/validation/scenarios.py`,
   `fiscal_model/distribution_table.py`, `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a
   sum or a percentage does not follow from the figures beside it, where a reason is claimed without evidence, and
   where a sentence cannot be understood by a reader who has not seen the code.
6. Search the whole repository (without `site_data/`, `planning/*_RECORD.md` and older plans) for a text that still
   describes the old way: incomes raised at one rate or with wages per return in the credits' scores, or children
   alone following CBO there.

Write the report as text, at most 120 lines: each error with file and line, what is wrong, the proof, and how much a
result moves by it. Then "Not shown", then what you checked and found in order.
