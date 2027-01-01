# Job 6: find errors in "the carbon taxes, worked out from emissions"

Read `common.md` first (this job starts from the branch `claude/carbon-tax-from-emissions` instead). You change
nothing and download nothing. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code.**

1. Read `planning/lanes/REVIEW_carbon_tax.md` for what the change is meant to do and what came out.
2. Read the change: `git diff origin/main...origin/claude/carbon-tax-from-emissions -- '*.py'`, above all
   `fiscal_model/carbon_tax.py`, `scripts/build_energy_inputs.py`, `fiscal_model/derivation.py`,
   `fiscal_model/validation/scenarios.py`, `fiscal_model/validation/core.py`, `fiscal_model/preset_handler.py`,
   `fiscal_model/household_response.py`, `fiscal_model/dynamic_view.py`, and the two tables in
   `fiscal_model/data_files/energy/`.
3. Look for real errors: a calendar year mixed up with a fiscal year, a tax that starts in the wrong year, real and
   nominal dollars or two price indexes mixed up, metric and short tons, million and billion, a group or a gas counted
   twice or left out, the wrong case or vintage behind a comparison, the share for other taxes taken from the wrong
   year or twice, the response taken twice, a first year that carries money from a year before the tax, a sign, an
   answer kept under a key that is too coarse, a field of the shared link or the API that is dropped, a page or a
   comparison that still takes the old path through `climate.py`, a docstring that says what the code does not do.
4. Work out the $50 page for two years (2026 and 2031) yourself from the two tables, in a short script outside the
   repository that does not import `fiscal_model.carbon_tax`. The equations are in the docstring and the chapter
   "Carbon Tax" of `docs/METHODOLOGY.md`. Say by how much your figures differ.
5. Prove each error with a short script outside the repository and its output. Without a number it goes under "Not
   shown".

**Part B, the texts.**

6. Read the same diff for `docs/`, `planning/`, `README.md`, `CLAUDE.md`, `web/`, `fiscal_model/assistant/knowledge/`,
   `fiscal_model/validation/public_limitations.py`, `fiscal_model/validation/benchmark_sources.py` and
   `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a sum or a percentage does not follow
   from the figures beside it, where a reason is claimed without evidence, and where a sentence cannot be understood
   by a reader who has not seen the code. The main readers are students and journalists.
7. Search the whole repository (without `site_data/`, `planning/*_RECORD.md` and older plans) for a text that still
   describes the old way: one amount for every year, 5.0 billion tons, a 50% factor, a response set by hand, a
   comparison on other years, or a count of 47, 73 or 12 comparisons.

Write the report as text, at most 120 lines: each error with file and line, what is wrong, the proof, and how much a
result moves by it. Then "Not shown", then what you checked and found in order.
