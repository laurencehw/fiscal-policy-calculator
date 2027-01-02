# Job 14: find errors in "two pages on the clean-energy credits that are left"

Read `common.md` first (this job starts from the branch `claude/clean-energy-credits-left` instead). You change nothing and
download nothing into the repository. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code and the numbers.**

1. Read `planning/lanes/REVIEW_clean_energy_left.md` for what the change is meant to do and what came out.
2. Read the change: `git diff origin/claude/last-typed-amounts...origin/claude/clean-energy-credits-left -- '*.py' '*.yaml'`, above all
   `fiscal_model/climate.py`, `fiscal_model/validation/scenarios.py`, `fiscal_model/validation/public_limitations.py`,
   `fiscal_model/household_response.py`, `fiscal_model/preset_ids.py` and `tests/test_climate.py`. The data are in
   `fiscal_model/data_files/energy/clean_energy_credits.csv` (the rows with `july_2026`).
3. Look for real errors: the rule for the first fiscal year; the extra amount in the last year of a count by calendar years
   (`still_to_come`) and its mark `calendar_years`; a credit in `STILL_OPEN` that nobody can earn in 2027, or one left out
   that somebody can (the law of July 2025, Public Law 119-21, as in the Congressional Research Service's R49533 and IN12625 on
   everycrsreport.com); the amounts of the Joint Committee on Taxation in `JOINT_COMMITTEE_2027_TO_2030` against its table in
   JCX-56-26 if you can open it; which pages exclude each other on Build; a place that lists every page and lacks one of
   the two (search for `carbon-tax-25` and compare).
4. Work out the two ten-year amounts ($271.7 billion and $118.4 billion) and the one for the comparison ($123.6 billion) yourself from
   the CSV, in a short script outside the repository that does not import `fiscal_model.climate`.
5. Prove each error with a short script and its output, or with the page of the source. Without that it goes under "Not shown".

**Part B, the texts.**

6. Read the same diff for `docs/`, `planning/`, `README.md`, `web/`, `fiscal_model/app_data.py`, `fiscal_model/policy_status.py`,
   `fiscal_model/current_law_view.py`, `fiscal_model/validation/`, `fiscal_model/assistant/knowledge/` and
   `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a sum does not follow from the figures beside
   it, where a reason is claimed without evidence, and where a student or a journalist could not follow a sentence.

Write the report as text, at most 60 lines: each error with file and line, what is wrong, the proof, and how much a result moves
by it. Then "Not shown", then in five lines what you checked and found in order.
