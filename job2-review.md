# Job 2: find errors in the code of "the families of each year"

Read `common.md` first. You change nothing. You are the second reader of this code, and nobody has told you where it
could be wrong.

1. Read `planning/lanes/REVIEW_families_of_each_year.md` (sections 1 to 4 and 7) for what the code is meant to do.
2. Read the Python of the change:
   `git diff origin/claude/incomes-on-tax-returns...origin/claude/household-incomes-of-each-year -- '*.py'`,
   above all `fiscal_model/microsim/families_by_year.py`, `year_law.py`, `fiscal_model/cbo_population.py`,
   `household_response.py`, `pay_by_income.py`, `tax_exemption.py`, `credits_current_law.py`.
3. Look for real errors: a number of people or an amount of income counted twice or lost, a weight used where a
   count is meant, a year or an edition that is mixed up, an answer kept under a key that is too coarse, a unit, a
   division by zero, a case that no test holds, a statement in a docstring that the code does not do.
4. Prove each one. Write a short script outside the repository, run it, and give its output. If you cannot show an
   error with a number, list it under "Not shown".

Write `report-2.md`, at most 100 lines: each error with file and line, what goes wrong, the proof, and how much a result
moves by it. Then "Not shown". If you find no error, say so and list what you checked.
