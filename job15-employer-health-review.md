# Job 15: find errors in "what employer health coverage costs the income tax"

Read `common.md` first (this job starts from the branch `claude/employer-health-cost` instead). You change nothing and
download nothing into the repository. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code and the numbers.**

1. Read `planning/lanes/REVIEW_employer_health_cost.md` for what the change is meant to do and what it expected.
2. Read the change: `git diff origin/claude/clean-energy-credits-left...origin/claude/employer-health-cost -- '*.py' '*.yaml'`, above all
   `fiscal_model/employer_health_limit.py`, `fiscal_model/validation/core.py`, `fiscal_model/validation/cbo_scores.py`,
   `fiscal_model/validation/policy_classes.py`, `fiscal_model/validation/credibility.py`, `fiscal_model/tax_expenditures_core.py` and
   `tests/test_employer_health_limit.py`. The data are in `fiscal_model/data_files/tax_expenditures/employer_health_exclusion_cost.csv`.
3. Look for real errors: the share of the exclusion that is income tax (the same year and the same list for both parts?); the
   three quarters of a calendar year in its own fiscal year; the first fiscal year with a limit; the limits and percentiles
   of CBO's three options (the year they are stated in and the year of the premiums they come from); the chained prices that carry
   them; what each older option takes from its own time; an answer kept from one projection and used for another; a
   place that still uses the old amounts ($250 billion a year, a response of 20%, 524.8, 656.0, 608.1, 659.9).
4. Work out three ten-year amounts yourself from the CSV and the plan's table of limits, in a short script outside the repository
   that does not import `fiscal_model.employer_health_limit`: the page ($604.3 billion over fiscal 2026 to 2035), the option of
   December 2024 ($701.8 billion over 2025 to 2034) and the option of December 2022 ($556.6 billion over 2023 to 2032).
   Premiums are lognormal by kind of plan, and the shares of the kinds are in `employer_health_premium_distribution.csv`.
5. Check the amounts in the CSV against their documents where you can open them: the Treasury's two spreadsheets on
   home.treasury.gov (its line on employer contributions for medical insurance, and the footnote with the payroll tax), and
   CBO's and the Joint Committee's documents if they let you.
6. Prove each error with a short script and its output, or with the page of the source. Without that it goes under "Not shown".

**Part B, the texts.**

7. Read the same diff for `docs/`, `planning/`, `README.md`, `web/`, `classroom/`, `fiscal_model/validation/`,
   `fiscal_model/assistant/knowledge/` and `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a sum
   does not follow from the figures beside it, where a reason is claimed without evidence, where a text still describes the old
   method, and where a student or a journalist could not follow a sentence.

Write the report as text, at most 60 lines: each error with file and line, what is wrong, the proof, and how much a result moves
by it. Then "Not shown", then in five lines what you checked and found in order.
