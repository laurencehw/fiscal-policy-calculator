# Job 7: find errors in "the four temporary deductions, family by family"

Read `common.md` first (this job starts from the branch `claude/temporary-deductions-by-year` instead). You change
nothing and download nothing. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code.**

1. Read `planning/lanes/REVIEW_temporary_deductions.md` for what the change is meant to do and what came out.
2. Read the change: `git diff origin/main...origin/claude/temporary-deductions-by-year -- '*.py'`, above all
   `fiscal_model/temporary_deductions.py`, `fiscal_model/distribution_laws.py`, `fiscal_model/distribution_table.py`,
   `fiscal_model/distribution_engine.py`, `tests/test_temporary_deductions.py`, and what the new module calls:
   `fiscal_model/microsim/year_law.py`, `fiscal_model/microsim/families_by_year.py`,
   `fiscal_model/additional_deductions.py`, `fiscal_model/yearly_policy.py`, `fiscal_model/receipts_timing.py`.
3. Look for real errors: the law's amounts, limits and steps against 26 U.S.C. 224, 225, 163(h)(4) and 151(d)(5)(C)
   (open them at www.law.cornell.edu); a deduction counted twice because today's law has it already; a year of prices,
   wages or law that is one off; a return counted as a family or the other way round; dependents' own returns; a
   weight above the number of returns; the amount set so that it gives the Treasury's average in the wrong place; car
   loans of several ages; the 5.1% for older people taken twice or in the wrong place; an answer kept under a key that
   is too coarse; the part of a year that is paid in the next fiscal year; a start year after 2029; a sign; a field of
   the API that is dropped; a page, a comparison or "Who pays" that still takes the old path; a docstring that says
   what the code does not do.
4. Work out one year yourself, tax year 2029 for older people and for overtime, in a short script outside the
   repository. It may use `fiscal_model.microsim.year_law` (the families and the law of the year) and
   `fiscal_model/data_files/deductions/claims_ty2025.csv`, and must not import `fiscal_model.temporary_deductions`.
   The method is in the plan and in `docs/METHODOLOGY.md`, "The Four Deductions That End after 2028". Say by how much
   your two costs differ from $27.62 billion and $13.10 billion.
5. Prove each error with a short script outside the repository and its output. Without a number it goes under "Not
   shown".

**Part B, the texts.**

6. Read the same diff for `docs/`, `planning/`, `README.md`, `CLAUDE.md`, `web/`,
   `fiscal_model/validation/public_limitations.py`, `fiscal_model/app_data.py` and `fiscal_model/data_files/`. Say where
   two texts disagree on a figure, where a sum or a percentage does not follow from the figures beside it, where a
   reason is claimed without evidence, and where a sentence cannot be understood by a reader who has not seen the code.
   The main readers are students and journalists.
7. Search the whole repository (without `site_data/`, `planning/*_RECORD.md` and older plans) for a text that still
   describes the old way: one tax saving per dollar for every year, an average deduction held at its level of 2025, a
   split by the IRS's income classes of 2022 for these four pages, or an average of 26.8% over the real-policy checks.

Write the report as text, at most 110 lines: each error with file and line, what is wrong, the proof, and how much a
result moves by it. Then "Not shown", then what you checked and found in order.
