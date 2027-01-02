# Job 11: find errors in "the clean-energy credits, on the Treasury's list of what each one costs"

Read `common.md` first (this job starts from the branch `claude/clean-energy-credits` instead). You change nothing and
download nothing into the repository. You are the second reader, and nobody has told you where it could be wrong.

**Part A, the code and the numbers.**

1. Read `planning/lanes/REVIEW_clean_energy_credits.md` for what the change is meant to do and what came out.
2. Read the change: `git diff origin/claude/charity-limit...origin/claude/clean-energy-credits -- '*.py'`, above all
   `fiscal_model/climate.py`, `scripts/build_clean_energy_credits.py`, `fiscal_model/current_law_view.py`,
   `fiscal_model/validation/scenarios.py`, `fiscal_model/validation/public_limitations.py`,
   `fiscal_model/validation/target_revisions.py`, `fiscal_model/ui/preset_validation.py` and `tests/test_climate.py`.
   The data are in `fiscal_model/data_files/energy/clean_energy_credits.csv`.
3. Open the two lists of the Treasury and compare: home.treasury.gov/system/files/131/Tax-Expenditures-FY2026.pdf (November
   2024) and home.treasury.gov/system/files/131/Tax-Expenditures-FY2028.pdf (December 2026). Check at least thirty amounts
   of the file, among them every credit for fiscal 2026 and 2034 in the first list and 2026 and 2035 in the second, and the
   Treasury's texts beside the lines.
4. Look for real errors: a credit of Public Law 117-169 (2022) that is missing from the fourteen lines or does not belong
   there; payments counted twice or left out; units; the first fiscal year's rule; the year in which each credit ends
   under the 2022 law, and so which of them the extension should carry (26 U.S.C. 25C, 25D, 25E, 30C, 30D, 45L, 45U, 45V, 45W,
   45X, 45Y, 45Z, 48C, 48E, 45Q and 179D as they stood before July 4, 2025); the size of the last full year for 45X, which
   falls in steps from 2030; the reading of the one vehicles line as three credits, and its negative amounts after 2033;
   2035 as a copy of 2034; a start year before 2024 or after 2034; the row that ends the credits in fiscal 2026 while its
   ten years begin with 2025; the amount left under today's law on an archived page, and whether a cost is called a
   saving anywhere; Build, Compare, the older Streamlit app, `api.py`, `engine/build.py` or Ask still reading something
   that `climate.py` no longer has; a docstring that says what the code does not do.
5. Work out the three ten-year amounts yourself from the PDF's tables, in a short script outside the repository that does not
   import `fiscal_model.climate`. Say by how much they differ from $1,126.4 billion, $166.3 billion and $232.4 billion.
6. Prove each error with a short script outside the repository and its output, or with the page of the source. Without
   a number or a page it goes under "Not shown".

**Part B, the texts.**

7. Read the same diff for `docs/`, `planning/`, `README.md`, `CLAUDE.md`, `web/`, `fiscal_model/validation/`,
   `fiscal_model/app_data.py`, `fiscal_model/policy_status.py`, `fiscal_model/assistant/knowledge/` and
   `fiscal_model/data_files/`. Say where two texts disagree on a figure, where a sum or a percentage does not follow from
   the figures beside it, where a reason is claimed without evidence, and where a sentence cannot be understood by a
   reader who has not seen the code. The main readers are students and journalists.
8. Search the whole repository (without `site_data/`, `planning/*_RECORD.md`, older plans, `docs/CHANGELOG.md` and
   `docs/VALIDATION_NOTES.md`) for a text that still describes the old way: $783 billion typed in or spread evenly, 1.5
   million vehicles that grow by 15% a year, $400 billion for the extension, a figure of $182 billion for the credits on
   vehicles, $14.2 billion as their first score, 76 real-policy checks and 10 tuned ones, or 25 parts on the methods page.

Write the report as text, at most 100 lines: each error with file and line, what is wrong, the proof, and how much a
result moves by it. Then "Not shown", then what you checked and found in order.
