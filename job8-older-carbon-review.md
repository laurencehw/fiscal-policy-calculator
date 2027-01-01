# Job 8: find errors in "CBO's carbon taxes of 2018, 2020 and 2022"

Read `common.md` first (this job starts from the branch `claude/carbon-tax-older-options` instead). You change
nothing and download nothing. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code.**

1. Read `planning/lanes/REVIEW_carbon_tax_older_volumes.md` for what the change is meant to do and what came out.
2. Read the change: `git diff 3dd1eb9d...origin/claude/carbon-tax-older-options -- '*.py'`, above all
   `fiscal_model/carbon_tax.py`, `scripts/build_energy_inputs.py`, `scripts/extract_cbo_options_multi_volume.py`,
   `fiscal_model/validation/cbo_scores.py`, `fiscal_model/validation/preregistered.py` and
   `fiscal_model/validation/core.py`, and the three tables in `fiscal_model/data_files/energy/`.
3. Look for real errors: a calendar year mixed up with a fiscal year, a tax that starts in the wrong year or rises
   from the wrong year, real and nominal dollars or two price indexes mixed up, consumer prices of the wrong date, a
   percentage for other taxes from the wrong document or year, a set of emissions that goes with another volume, the
   ratio of the two counts of CO2 turned upside down or taken twice, other gases counted twice, an answer kept under a
   key that is too coarse (two sets that share one cached result), ten years that are not the ten years of CBO's
   figure, a docstring that says what the code does not do.
4. Work out four years yourself from the tables in `fiscal_model/data_files/`, in a short script outside the
   repository that does not import `fiscal_model`: the option of 2018 in the calendar years 2019 and 2028, and the
   first design of 2022 (rising 5% a year above inflation) in 2023 and 2032. The equations are in the docstring of
   `carbon_tax.py` and in the chapter "Carbon Tax" of `docs/METHODOLOGY.md`. Give for each year: the tax per ton, the
   CO2 left after the response by group, and the receipts after the loss in other taxes. Say by how much your figures
   differ from what `fiscal_model.carbon_tax` gives.
5. Prove each error with a short script outside the repository and its output. Without a number it goes under "Not
   shown".

**Part B, the texts.**

6. Read the same diff for `docs/`, `planning/`, `README.md`, `CLAUDE.md`, `fiscal_model/assistant/knowledge/` and
   `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a sum or a percentage does not follow
   from the figures beside it, where a reason is claimed without evidence, and where a sentence cannot be understood
   by a reader who has not seen the code.
7. Search the repository (without `site_data/`, `planning/*_RECORD.md` and older plans) for a text that still gives
   the old figures: 7.9% or -1,729.1 for the $50 tax of 2019, 50 option checks, 3 rows on carbon taxes, 44 as the
   floor of option checks within 25%.

Write the report as text, at most 80 lines: each error with file and line, what is wrong, the proof, and how much a
result moves by it. Then "Not shown", then what you checked and found in order.
